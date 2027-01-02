"""QSLEUTH for measured data: every Pauli value is an average over a finite number of shots.

    from qsleuth import Bloch
    from noisy import NoisySleuth
    s = NoisySleuth(Bloch(2), shots=128).fit(trajectories)
    s.K, s.atoms, s.attribute(new_trajectory)

What differs from QSleuth.fit:
  counting   starts with more processes than there can be and merges pairs. Merging two samples of ONE process
             raises the summed squared error by about m*m noise units (m*m numbers fewer to fit); merging two
             different processes raises it by far more. A pair is merged while the rise stays under CUT * m*m.
  maps       noisy states are regressed on noisy states, which bends the map. The noise of a Pauli value c is
             known, (1 - c^2) / shots, and is taken out of the normal equations.
  physical   every map is projected onto the completely positive ones, so this no longer depends on clean data.

  pull       shift=True adds the pull toward a fixed state that every process with energy loss has. misfit() says
             whether the processes found explain the data.

It needs the shot count, one process per trajectory for as long as all its shots take, and K below K0.
Preparation errors do not matter (the first state is measured too). Misread outcomes do: pass their known rate per
qubit as misread=..., or every map comes out as D M D^-1 instead of M (same eigenvalues, other entries).
Bad input (missing values, values outside -1 to 1, a wrong shape, no shots) is refused with a ValueError.
NumPy only.
"""
import numpy as np

CUT = 3.0


def weights(n_qubits):
    """How many qubits each Pauli product touches, in the order of qsleuth.pauli_basis."""
    w = np.zeros(1, int)
    for _ in range(n_qubits): w = np.array([a + (b > 0) for a in w for b in range(4)])
    return w[1:]


class NoisySleuth:
    def __init__(self, bloch, shots, K0=20, starts=12, seed=0, cut=CUT, subtract=True, project=True, misread=0.0, least=4, grow=1.25, shift=False):
        if not (np.isscalar(shots) and np.isfinite(shots) and shots >= 2): raise ValueError(f'shots is the number of outcomes behind every value, at least 2; got {shots!r}')
        if not 0 <= misread < 0.5: raise ValueError(f'misread is the chance to misread one qubit, from 0 to below 0.5; got {misread!r}')
        self.B, self.shots, self.K0, self.starts, self.seed = bloch, shots, K0, starts, seed
        self.cut, self.subtract, self.project, self.least = cut, subtract, project, least
        self.grow, self.shift = grow, shift
        self.shrink = (1 - 2 * misread) ** weights(bloch.n)
        self._choi_basis()

    # ---------- the Choi matrix as a linear function of the map ----------
    def _choi_basis(self):
        d, m, P = self.B.d, self.B.m, self.B.P
        self.J0 = np.eye(d * d, dtype=complex) / d
        # J = J0 + sum_ab M[a, b] T[a, b] with T[a, b] = conj(P_b) (x) P_a / d
        self.T = np.array([[np.kron(P[b].conj(), P[a]) / d for b in range(m)] for a in range(m)])
        self.unit = np.real(np.vdot(self.T[0, 0], self.T[0, 0]))
        if self.shift:                                             # one more column: the pull toward a fixed state
            self.T = np.concatenate([self.T, np.array([[np.kron(np.eye(d), P[a]) / d] for a in range(m)])], 1)

    def _checked(self, X, what, states=1):
        """Refuses data that would otherwise give a confident wrong answer: X is trajectories x states x Pauli values."""
        X = np.asarray(X, float); m = self.B.m
        if X.ndim != 3 or X.shape[2] != m: raise ValueError(f'{what}: expected trajectories x states x {m} Pauli values, got the shape {X.shape}')
        if len(X) < 1 or X.shape[1] < states: raise ValueError(f'{what}: needs at least one trajectory of {states} state(s), got the shape {X.shape}')
        if not np.isfinite(X).all(): raise ValueError(f'{what}: {int(np.sum(~np.isfinite(X)))} values are missing or infinite')
        if np.abs(X).max() > 1 + 1e-9: raise ValueError(f'{what}: averages of +1 and -1 lie between -1 and 1, found {X.flat[np.abs(X).argmax()]:.3g}')
        return X

    def _in(self, X):
        """States before a step as the maps need them: misreads undone, and a constant 1 added when shift is on."""
        X = np.asarray(X, float) / self.shrink
        return np.concatenate([X, np.ones(X.shape[:-1] + (1,))], -1) if self.shift else X

    def choi(self, M):
        return self.J0 + np.einsum('ab,abij->ij', M, self.T)

    def _back(self, J):
        return np.real(np.einsum('abij,ij->ab', self.T.conj(), J - self.J0)) / self.unit

    def physical(self, M, tol=1e-9, rounds=400):
        """The nearest completely positive map (Dykstra), then mixed with noise by the last 1e-9 or so if needed."""
        J = self.choi(M); p = np.zeros_like(J)
        for _ in range(rounds):
            w, V = np.linalg.eigh(J + p)
            if w[0] >= 0 and not p.any(): return M
            Y = (V * np.clip(w, 0, None)) @ V.conj().T
            p = J + p - Y; J = self.choi(self._back(Y))
            if np.linalg.eigvalsh(J)[0] > -tol: break
        M = self._back(J); low = np.linalg.eigvalsh(self.choi(M))[0]
        if low < 0: M = M * (1 / self.B.d) / (1 / self.B.d - low * (1 + 1e-6))
        return M

    # ---------- fits ----------
    # Everything the search needs of a trajectory is in three sums: G = x'x, C = y'x and q = the sum of y squared.
    @staticmethod
    def _sums(X, Y):
        return np.einsum('nta,ntb->nab', X, X), np.einsum('nta,ntb->nab', Y, X), np.sum(Y ** 2, axis=(1, 2))

    @staticmethod
    def _plain(G, C, lam=0.5):
        return np.linalg.solve(G + lam * np.eye(G.shape[-1]), np.swapaxes(C, -1, -2)).swapaxes(-1, -2)

    @staticmethod
    def _cost(A, G, C, q):
        """Summed squared error of every map (columns) on every set of sums (rows)."""
        A = np.asarray(A); n = len(q)
        return q[:, None] - 2 * C.reshape(n, -1) @ A.reshape(len(A), -1).T \
            + G.reshape(n, -1) @ (A.swapaxes(1, 2) @ A).reshape(len(A), -1).T

    @staticmethod
    def _pool(a, K, *S):
        H = np.eye(K)[a].T
        return [np.tensordot(H, v, 1) for v in S]

    def _map(self, x, y, lam=0.5):
        G = x.T @ x
        if self.subtract:
            m = len(self.shrink); noise = np.sum(1 / self.shrink ** 2 - x[:, :m] ** 2, 0) / (self.shots - 1)
            G = G - np.diag(np.append(noise, np.zeros(x.shape[1] - m)))
        w, V = np.linalg.eigh(G)
        M = y.T @ x @ (V / np.maximum(w, lam)) @ V.T
        return self.physical(M) if self.project else M

    def _settle(self, A, S, rounds=20):
        last = None
        for _ in range(rounds):
            a = self._cost(A, *S).argmin(1); size = np.bincount(a, minlength=len(A))
            keep = size >= self.least
            if keep.any() and not keep.all():
                A = A[keep]; last = None; continue
            if last is not None and np.array_equal(a, last): break
            last = a; A = self._plain(*self._pool(a, len(A), *S[:2]))
        return A

    def _start(self, S, r):
        G, C, q = S; one = lambda i: self._plain(G[i], C[i])
        A = [one(r.integers(len(q)))]
        while len(A) < self.K0:
            e = self._cost(A, *S).min(1); p = np.maximum(e, 0) + 1e-12
            A.append(one(r.choice(len(q), p=p / p.sum())))
        return self._settle(np.array(A), S)

    def limit(self, n, p):
        """Noise alone, cut in two along its longest direction, looks like two processes: the cut gains about
        (2/pi) (sqrt(n) + sqrt(p))^2 / p units for n members and p numbers per map. Ask for a quarter more than that."""
        return np.maximum(self.cut, self.grow * 2 / np.pi * (n ** 0.5 + p ** 0.5) ** 2 / p)

    def _merge(self, A, S, values):
        p = A[0].size; rises = []
        while len(A) > 1:
            K = len(A); a = self._cost(A, *S).argmin(1); size = np.bincount(a, minlength=K)
            G, C, q = self._pool(a, K, *S)
            own = np.diag(self._cost(A, G, C, q)); unit = own.sum() / max(1, values - K * p) * p
            i, j = np.triu_indices(K, 1)
            Gp, Cp, qp = G[i] + G[j], C[i] + C[j], q[i] + q[j]; M = self._plain(Gp, Cp)
            joint = qp - 2 * np.sum(M * Cp, axis=(1, 2)) + np.sum((M @ Gp) * M, axis=(1, 2))
            rise = (joint - own[i] - own[j]) / unit
            limit = self.limit(size[i] + size[j], p); b = int((rise / limit).argmin())
            rises.append(float(rise[b]))
            if rise[b] > limit[b]: break
            A = self._settle(np.concatenate([np.delete(A, [i[b], j[b]], 0), M[b:b + 1]]), S)
        return A, rises

    def _pair(self, X, Y):
        X, Y = self._checked(X, 'states before'), self._checked(Y, 'states after')
        if X.shape != Y.shape: raise ValueError(f'states before and after do not match: {X.shape} and {Y.shape}')
        return X, Y

    # ---------- use ----------
    def fit(self, trajs):
        T = self._checked(trajs, 'fit', 2)
        return self.fit_pairs(T[:, :-1], T[:, 1:])

    def fit_pairs(self, X, Y):
        """X[n, i] is a state before and Y[n, i] the state after the unknown process number n acted on it."""
        X, Y = self._pair(X, Y)
        if len(X) < self.least: raise ValueError(f'fit: {len(X)} trajectories, but a group needs at least {self.least} (least=...)')
        X, Y = self._in(X), np.asarray(Y, float) / self.shrink; m, c = Y.shape[2], X.shape[2]
        S = self._sums(X, Y); values = Y.size; r = np.random.default_rng(self.seed)
        runs = [self._merge(self._start(S, r), S, values) for _ in range(self.starts)]
        cost = [self._cost(A, *S).min(1).sum() for A, _ in runs]
        unit = min(v / max(1, values - len(A) * m * c) for v, (A, _) in zip(cost, runs)) * m * c
        best = min(range(len(runs)), key=lambda i: cost[i] / unit + self.cut * len(runs[i][0]))
        self.maps, self.rises = runs[best]                         # the maps the sorting uses, not corrected
        self.groups = a = self._cost(self.maps, *S).argmin(1)
        self.atoms = [self._map(X[a == k].reshape(-1, c), Y[a == k].reshape(-1, m)) for k in range(len(self.maps))]
        self.K = len(self.atoms)
        self.at_limit = self.K >= self.K0                          # then K0 was too small and K is a lower bound
        self.agree = sum(len(A) == self.K for A, _ in runs)
        self.choi_min = [float(np.linalg.eigvalsh(self.choi(M))[0]) if self.shift else self.B.choi_min_eig(M) for M in self.atoms]
        return self

    def attribute(self, traj):
        t = self._checked(np.asarray(traj, float)[None], 'attribute', 2)[0]
        return int(self._cost(self.atoms, *self._sums(self._in(t[None, :-1]), t[None, 1:] / self.shrink))[0].argmin())

    def _misses(self, trajs):
        T = self._checked(trajs, 'error radii', 2); X, Y = self._in(T[:, :-1]), T[:, 1:] / self.shrink
        a = self._cost(self.atoms, *self._sums(X, Y)).argmin(1)
        return np.array([np.linalg.norm(X[i] @ self.atoms[k].T - Y[i], axis=1) for i, k in enumerate(a)])

    def calibrate(self, trajs, level=0.9):
        """Error radius for each step, from trajectories that were not used in fit()."""
        s = np.sort(self._misses(trajs), 0); n = len(s)
        self.radius = s[min(n, int(np.ceil((n + 1) * level))) - 1]
        return self

    def covered(self, trajs):
        return self._misses(trajs) <= self.radius

    def misfit(self, trajs):
        """For each trajectory and step: the squared error in units of the KNOWN shot noise. 1 on average means that
        the processes found explain the data. Well above 1, also on data not used in fit(): something is missing, like
        a pull toward a fixed state (shift=True), a memory, a change on the way, or more processes."""
        T = self._checked(trajs, 'misfit', 2)
        return self.misfit_pairs(T[:, :-1], T[:, 1:])

    def misfit_pairs(self, X, Y):
        """The same for states before (X[n, i]) and after (Y[n, i]) process number n."""
        X, Y = self._pair(X, Y); X, Y = self._in(X), Y / self.shrink; m = Y.shape[2]
        a = self._cost(self.atoms, *self._sums(X, Y)).argmin(1); noise = lambda v: np.maximum(1 / self.shrink ** 2 - v ** 2, 0) / (self.shots - 1)
        out = np.empty(Y.shape[:2])
        for i, k in enumerate(a):
            M = self.atoms[k]
            for j in range(Y.shape[1]):
                S = np.diag(noise(Y[i, j]) + 1e-9) + (M[:, :m] * noise(X[i, j, :m])) @ M[:, :m].T
                r = Y[i, j] - M @ X[i, j]; out[i, j] = r @ np.linalg.solve(S, r) / m
        return out


def measure(traj, shots, rng, misread=0.0, n_qubits=2):
    """What an experiment returns: each Pauli value from `shots` outcomes, each qubit misread with the given chance."""
    c = np.asarray(traj) * (1 - 2 * misread) ** weights(n_qubits)
    return 2 * rng.binomial(shots, np.clip((1 + c) / 2, 0, 1)) / shots - 1
