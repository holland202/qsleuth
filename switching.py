"""QSLEUTH for processes that change on the way: a trajectory may start under one process and go on under another.

    from qsleuth import Bloch
    from switching import SwitchSleuth
    s = SwitchSleuth(Bloch(2), shots=512).fit(trajectories)
    s.K, s.atoms, s.path                 # path[n, t] is the process that acted on trajectory n in step t

NoisySleuth sorts whole trajectories, so every kind of change looks like one more process. This starts from its maps, gives
every single step to a process (the cheapest path, with a price on every change), fits the maps again, and drops a map
as long as the data are explained nearly as well without it. All costs are in units of the known shot noise.
"""
import numpy as np
from noisy import NoisySleuth


class SwitchSleuth:
    def __init__(self, bloch, shots, price=None, shift=True, **opt):
        if price is not None and not price >= 0: raise ValueError(f'price is what one change costs, 0 or more; got {price!r}')
        self.base = NoisySleuth(bloch, shots, shift=shift, **opt); self.price = price; self.shots = shots

    def _costs(self, A, X, Y):
        """chi squared of every step under every map; X, Y: n x t x numbers"""
        s = self.base; m = Y.shape[2]; v = lambda c: np.maximum(1 / s.shrink ** 2 - c ** 2, 0) / (self.shots - 1)
        vx, vy = v(X[:, :, :m]), v(Y) + 1e-9
        return np.stack([np.sum((Y - X @ M.T) ** 2 / (vy + vx @ (M[:, :m] ** 2).T), 2) for M in A], 2)

    def _paths(self, C):
        """The cheapest path of every trajectory (Viterbi) and its cost, changes included."""
        n, t, K = C.shape; best = C[:, 0].copy(); back = np.zeros((n, t, K), int)
        for q in range(1, t):
            low = best.argmin(1); jump = best[np.arange(n), low] + self.price_now
            stay = best <= jump[:, None]; back[:, q] = np.where(stay, np.arange(K), low[:, None])
            best = np.where(stay, best, jump[:, None]) + C[:, q]
        path = np.empty((n, t), int); path[:, -1] = best.argmin(1)
        for q in range(t - 1, 0, -1): path[:, q - 1] = back[np.arange(n), q, path[:, q]]
        return path, best.min(1)

    def _maps(self, path, K, X, Y):
        return [self.base._map(X[path == k], Y[path == k]) for k in range(K)]

    def _settle(self, A, X, Y, rounds=12):
        last = None
        for _ in range(rounds):
            path, cost = self._paths(self._costs(A, X, Y)); used = np.unique(path)
            if len(used) < len(A): A = [A[k] for k in used]; last = None; continue
            if last is not None and np.array_equal(path, last): break
            last = path; A = self._maps(path, len(A), X, Y)
        path, cost = self._paths(self._costs(A, X, Y))
        return A, path, float(cost.sum())

    def fit(self, trajs):
        s = self.base; T = s._checked(trajs, 'fit', 3); s.fit(T); X, Y = s._in(T[:, :-1]), T[:, 1:] / s.shrink
        n, t, m = Y.shape; p = m * X.shape[2]
        self.price_now = self.price if self.price is not None else 2 * np.log(n * t * 10)
        A, path, cost = self._settle(list(s.atoms), X, Y); per_map = p * np.log(n * t)       # what one more map must earn
        while len(A) > 1:
            C = self._costs(A, X, Y); rise = [self._paths(np.delete(C, k, 2))[1].sum() - cost for k in range(len(A))]
            done = True
            for k in np.argsort(rise)[:3]:
                B, q, c = self._settle([a for i, a in enumerate(A) if i != k], X, Y)
                if c - cost < per_map: A, path, cost = B, q, c; done = False; break
            if done: break
        self.atoms, self.path, self.K = A, path, len(A)
        self.changes = np.sum(np.diff(path, axis=1) != 0, 1)
        self.misfit = self._costs(A, X, Y)[np.arange(n)[:, None], np.arange(t)[None], path] / m
        return self
