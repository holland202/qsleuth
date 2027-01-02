"""Confirming run for SHIFT-001. python test_shift.py [--sabotage]"""
import os, sys, time
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[v] = '1'   # one core per world
from multiprocessing import Pool
import numpy as np
from numpy.linalg import norm
import qsleuth
from qsleuth import Bloch
from noisy import NoisySleuth, measure

BAD = '--sabotage' in sys.argv
RECORDED = dict(S1=True, S2=True, S3=True, S4=True, S5=True, S6=True, S7=True, S8=True)


def haar(d, r):
    Q, R = np.linalg.qr(r.normal(size=(d, d)) + 1j * r.normal(size=(d, d)))
    return Q * (np.diag(R) / abs(np.diag(R)))


def near(r, scale=0.8, d=4):
    """A unitary near the identity, drawn like qsleuth.random_channel."""
    A = r.normal(size=(d, d)) + 1j * r.normal(size=(d, d)); H = (A + A.conj().T) / 2
    w, V = np.linalg.eigh(H * scale / norm(H))
    return V @ np.diag(np.exp(-1j * w)) @ V.conj().T


def damping(p):
    """Energy loss of one qubit: |1> falls to |0> with chance p."""
    return [np.array([[1, 0], [0, np.sqrt(1 - p)]]), np.array([[0, np.sqrt(p)], [0, 0]])]


def as_map(B, kraus):
    """The (15 x 16) matrix of a process: how it turns and shrinks the state, and in the last column where it pulls it."""
    act = lambda X: sum(k @ X @ k.conj().T for k in kraus)
    col = [act(P) / B.d for P in B.P] + [act(np.eye(B.d)) / B.d]
    return np.array([[np.real(np.trace(P @ c)) for c in col] for P in B.P])


def world(kind, seed, shots, K=5, n=460, steps=6):
    r = np.random.default_rng([seed, 11, shots]); B = Bloch(2); value = lambda R: np.real(np.einsum('aij,ji->a', B.P, R))
    if kind.startswith('memory'):                      # one process; a hidden qubit starts anywhere and is kept
        V = np.kron(near(r, 0.8), np.eye(2)); H = near(r, float(kind.split(':')[1]), 8); U = H @ V; truth, lab, T = None, None, []
        for _ in range(n):
            a, v = haar(4, r)[:, :1], haar(2, r)[:, :1]; J = np.kron(a @ a.conj().T, v @ v.conj().T); t = []
            for _ in range(steps + 1):
                t.append(value(np.einsum('iaja->ij', J.reshape(4, 2, 4, 2)))); J = U @ J @ U.conj().T
            T.append(t)
    else:
        truth = []
        for _ in range(K):
            U = near(r); p = r.uniform(0.05, 0.25, 2) if kind == 'loss' else (0, 0); g = np.exp(-0.06) if kind == 'even' else 1
            M = as_map(B, [np.kron(a, b) @ U for a in damping(p[0]) for b in damping(p[1])]); truth.append(g * M)
        lab = r.integers(0, K, n); T = []
        for k in lab:
            a = haar(4, r)[:, :1]; t = [value(a @ a.conj().T)]
            for _ in range(steps): t.append(truth[k] @ np.append(t[-1], 1))
            T.append(t)
    return B, truth, lab, np.array([measure(t, shots, r) for t in T])


def job(a):
    kind, seed, shots, shift = a[:4]
    B, truth, lab, T = world(kind, seed, shots); s = NoisySleuth(B, shots, shift=shift, project=len(a) < 5).fit(T[:260])
    out = dict(K=s.K, right=truth is not None and s.K == len(truth), choi=min(s.choi_min), fit=float(s.misfit(T[260:]).mean()), rec=np.nan, pull=np.nan)
    if truth is not None:
        full = [M if shift else np.hstack([M, np.zeros((15, 1))]) for M in s.atoms]; best = [min(full, key=lambda a: norm(a - M)) for M in truth]
        out['rec'] = float(np.mean([norm(a - M) for a, M in zip(best, truth)]))
        out['pull'] = float(np.mean([norm(a[:, -1] - M[:, -1]) for a, M in zip(best, truth)]))
    return out


def table(sets):
    flat = [(k, a) for k, v in sets.items() for a in v]
    with Pool() as p: res = p.map(job, [a for _, a in flat], chunksize=1)
    R = {k: [r for (q, _), r in zip(flat, res) if q == k] for k in sets}
    for k, v in R.items():
        fit = sorted(r['fit'] for r in v)
        print(f"{k:28s} right count {sum(r['right'] for r in v):2d} of {len(v)}  found {min(r['K'] for r in v)} to {max(r['K'] for r in v)}  misfit {fit[0]:.2f} to {fit[-1]:.2f}"
              f"  map error {np.mean([r['rec'] for r in v]):.3f}  pull error {np.mean([r['pull'] for r in v]):.3f}  smallest Choi {min(r['choi'] for r in v):+.1e}", flush=True)
    return R


def main():
    t0 = time.time(); W = range(100, 120); on, off = (False, True) if BAD else (True, False); raw = (1,) if BAD else ()
    far, near_ = ('memory:0.1', 'memory:0.3') if BAD else ('memory:0.3', 'memory:0.1')
    R = table({'loss 128 shift on': [('loss', w, 128, on) + raw for w in W], 'loss 512 shift on': [('loss', w, 512, on) + raw for w in W],
               'loss 512 shift off': [('loss', w, 512, off) for w in W], 'even 128 shift on': [('loss' if BAD else 'even', w, 128, on) for w in W],
               'even 128 shift off': [('even', w, 128, False) for w in W], 'memory 0.3, 512': [(far, w, 512, True) for w in W],
               'memory 0.1, 512': [(near_, w, 512, True) for w in W]})
    n = lambda k: sum(r['right'] for r in R[k]); mean = lambda k, f: float(np.mean([r[f] for r in R[k]])); fit = lambda k: [r['fit'] for r in R[k]]
    out = dict(
        S1=n('loss 128 shift on') >= 18 and n('loss 512 shift on') >= 18,
        S2=n('loss 512 shift off') <= 5 and all(r['K'] >= 5 for r in R['loss 512 shift off']),
        S3=n('even 128 shift on') >= 18 and mean('even 128 shift on', 'rec') <= 1.1 * mean('even 128 shift off', 'rec'),
        S4=max(fit('loss 512 shift on')) <= 1.10 and min(fit('loss 512 shift off')) >= 1.4,
        S5=mean('loss 128 shift on', 'pull') < 0.05 and mean('loss 512 shift on', 'pull') < 0.025,
        S6=min(r['choi'] for k in R if 'loss' in k and 'on' in k for r in R[k]) >= -1e-9,
        S7=sum(r['fit'] > 1.10 and r['K'] >= 2 for r in R['memory 0.3, 512']) >= 18,
        S8=sum(f <= 1.10 for f in fit('memory 0.1, 512')) >= 18)
    for k, v in out.items(): print(f"{k}: {'HELD' if v else 'FAILED'}")
    print(f"{sum(out.values())} of {len(out)} held, {time.time() - t0:.0f} s")
    return 0 if {k: bool(v) for k, v in out.items()} == RECORDED else 1


if __name__ == '__main__':
    if '--explore' in sys.argv:
        t0 = time.time(); W = range(1, 5)
        table({f'{kind} {S} {"shift" if sh else "plain"}': [(kind, w, S, sh) for w in W]
               for kind in ('loss', 'even', 'memory:0.1', 'memory:0.3') for S in (128, 512) for sh in (False, True)})
        print(f'{time.time() - t0:.0f} s')
    else:
        sys.exit(main())
