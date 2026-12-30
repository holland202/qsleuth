"""Confirming run for SWITCH-001. python test_switch.py [--sabotage]"""
import os, sys, time
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[v] = '1'   # one core per world
from multiprocessing import Pool
import numpy as np
from numpy.linalg import norm
import test_shift as W
from noisy import measure
from switching import SwitchSleuth

BAD = '--sabotage' in sys.argv
RECORDED = dict(W1=True, W2=True, W3=True, W4=True, W5=True, W6=True, W7=True)      # SWITCH-001.md


def world(seed, shots, K, once=0.0, hop=0.0, n=300, steps=6):
    """Processes with energy loss. once: the chance that a trajectory changes its process one time. hop: the chance at every step."""
    r = np.random.default_rng([seed, 17, shots]); B, truth, _, _ = W.world('loss', seed, shots, K, n=2)
    value = lambda R: np.real(np.einsum('aij,ji->a', B.P, R)); T, P = [], []
    other = lambda k: int((k + r.integers(1, K)) % K)
    for _ in range(n):
        path = [int(r.integers(K))]; at = int(r.integers(1, steps)) if r.random() < once else 0
        for q in range(1, steps): path.append(other(path[-1]) if q == at or r.random() < hop else path[-1])
        a = W.haar(4, r)[:, :1]; t = [value(a @ a.conj().T)]
        for k in path: t.append(truth[k] @ np.append(t[-1], 1))
        T.append(t); P.append(path)
    return B, truth, np.array(P), np.array([measure(t, shots, r) for t in T])


def job(a):
    if a[0] == 'memory':
        B, _, _, T = W.world('memory:1.0', a[1], a[2]); s = SwitchSleuth(B, a[2]).fit(T[:260])
        return dict(K=s.K, whole=s.base.K, right=False, fit=float(s.misfit.mean()), steps=np.nan, hit=0, true=0, alarm=0, calm=0, choi=0.0)
    seed, shots, K, once, hop, price = a; B, truth, P, T = world(seed, shots, K, once, hop); s = SwitchSleuth(B, shots, price=price).fit(T)
    who = np.array([int(np.argmin([norm(m - M) for M in truth])) for m in s.atoms]); true = np.any(np.diff(P, axis=1) != 0, 1); found = s.changes > 0
    return dict(K=s.K, whole=s.base.K, want=K, right=s.K == K, fit=float(s.misfit.mean()), steps=float(np.mean(who[s.path] == P)), hit=int(np.sum(found & true)),
                true=int(true.sum()), alarm=int(np.sum(found & ~true)), calm=int(np.sum(~true)), choi=min(float(np.linalg.eigvalsh(s.base.choi(m))[0]) for m in s.atoms))


def main():
    t0 = time.time(); w = range(100, 120); drawn = np.random.default_rng(8).integers(2, 7, 20); price = 1e9 if BAD else None
    sets = {'once 0.3, 512 shots': [(i, 512, int(k), 0.3, 0.0, price) for i, k in zip(w, drawn)], 'once 0.3, 128 shots': [(i, 128, int(k), 0.3, 0.0, price) for i, k in zip(w, drawn)],
            'no change, 512 shots': [(i, 512, int(k), 0.0, 0.0, 0.0 if BAD else None) for i, k in zip(w, drawn)], 'hops 0.2, 512 shots': [(i, 512, int(k), 0.0, 0.2, price) for i, k in zip(w, drawn)],
            'memory 1.0, 512 shots': [(i, 512, 2, 0.0, 0.0, None) if BAD else ('memory', i, 512) for i in w]}
    flat = [(k, a) for k, v in sets.items() for a in v]
    with Pool() as p: res = p.map(job, [a for _, a in flat], chunksize=1)
    R = {k: [r for (q, _), r in zip(flat, res) if q == k] for k in sets}
    tot = lambda k, f: sum(r[f] for r in R[k]); share = lambda k, f, g: tot(k, f) / max(1, tot(k, g)); n = lambda k: tot(k, 'right')
    for k, v in R.items():
        print(f"{k:22s} right number {n(k):2d} of {len(v)} (whole trajectories: {sum(r['whole'] == r.get('want') for r in v):2d})  steps sorted right {np.mean([r['steps'] for r in v]):.4f}  "
              f"changes found {tot(k, 'hit')} of {tot(k, 'true')}  false alarms {tot(k, 'alarm')} of {tot(k, 'calm')}  misfit {min(r['fit'] for r in v):.2f} to {max(r['fit'] for r in v):.2f}")
    a, b, c, h, m = sets
    out = dict(
        W1=n(a) >= 18 and n(b) >= 18, W2=sum(r['whole'] == r['want'] for r in R[a]) <= 8,
        W3=np.mean([r['steps'] for r in R[a]]) >= 0.99 and np.mean([r['steps'] for r in R[b]]) >= 0.97,
        W4=share(a, 'hit', 'true') >= 0.95 and share(a, 'alarm', 'calm') <= 0.01 and share(b, 'hit', 'true') >= 0.80 and share(b, 'alarm', 'calm') <= 0.01,
        W5=n(c) >= 18 and share(c, 'alarm', 'calm') <= 0.01, W6=n(h) >= 18 and np.mean([r['steps'] for r in R[h]]) >= 0.99,
        W7=max(r['fit'] for k in (a, c, h) for r in R[k]) <= 1.10 and min(r['fit'] for r in R[m]) >= 1.5)
    for k, v in out.items(): print(f"{k}: {'HELD' if v else 'FAILED'}")
    print(f"{sum(map(bool, out.values()))} of {len(out)} held, {time.time() - t0:.0f} s")
    return 0 if {k: bool(v) for k, v in out.items()} == RECORDED else 1


if __name__ == '__main__': sys.exit(main())
