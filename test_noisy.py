"""Confirming run for NOISE-001. python test_noisy.py [--sabotage]"""
import os, sys, time
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[v] = '1'   # one core per world
from multiprocessing import Pool
import numpy as np
from numpy.linalg import norm
import qsleuth
from qsleuth import Bloch, QSleuth
from noisy import NoisySleuth, measure

BAD = '--sabotage' in sys.argv
RECORDED = dict(N1=False, N2=True, N3=True, N4=True, N5=True, N6=True, N7=True)      # N1 failed and stays failed


def world(seed, shots, K=5, misread=0.0, per=52):
    qsleuth.RNG = np.random.default_rng([seed, 1]); r = np.random.default_rng([seed, 2, shots])
    B = Bloch(2)
    truth = [B.random_channel(entangling=(j < 3), gamma=0.06) for j in range(K)]
    draw = lambda n: (lab := qsleuth.RNG.integers(0, K, n),
                      [measure(B.trajectory(truth[j], 6, product_init=True), shots, r, misread) for j in lab])
    return B, truth, draw(per * K)[1], draw(150)[1], draw(150)


def judge(truth, atoms, attribute, fresh):
    rec = np.mean([min(norm(a - M) for a in atoms) for M in truth])
    who = [int(np.argmin([norm(a - M) for M in truth])) for a in atoms]
    return float(rec), float(np.mean([who[attribute(t)] == j for j, t in zip(*fresh)]))


def job(a):
    kind, seed, shots, K, flip, told, opt = a
    B, truth, train, cal, fresh = world(seed, shots, K, flip)
    if kind == 'old':
        s = QSleuth(B).fit(train); rec, acc = judge(truth, s.atoms, lambda t: s.attribute(t)[0], fresh)
        return dict(K=s.K, right=s.K == K, rec=rec, acc=acc, choi=min(s.choi), cov=None)
    s = NoisySleuth(B, shots, misread=flip if told else 0.0, **opt).fit(train).calibrate(cal)
    if BAD: s.radius = s.radius / 2
    rec, acc = judge(truth, s.atoms, s.attribute, fresh)
    return dict(K=s.K, right=s.K == K, rec=rec, acc=acc, choi=min(s.choi_min), cov=float(np.mean(s.covered(fresh[1]))))


def main():
    t0 = time.time(); W = range(100, 120)
    cut, sub, proj = (dict(cut=30.0), dict(subtract=False), dict(project=False)) if BAD else ({}, {}, {})
    many = np.random.default_rng(7).integers(1, 9, 20)
    sets = {('count', S): [('new', w, S, 5, 0, False, cut) for w in W] for S in (32, 64, 128, 512)}
    sets['drawn'] = [('new', 200 + i, 64, int(k), 0, False, cut) for i, k in enumerate(many)]
    if BAD:
        sets['maps', 64] = [('new', w, 64, 5, 0, False, sub) for w in W]
        sets['maps', 128] = [('new', w, 128, 5, 0, False, sub) for w in W]
        sets['choi'] = [('new', w, 128, 5, 0, False, proj) for w in W]
    sets['old'] = [('old', w, 64, 5, 0, False, {}) for w in list(W)[:8]]
    sets['clean'] = [('new', w, 2048, 5, 0, False, {}) for w in W]
    sets['silent'] = [('new', w, 2048, 5, 0.03, False, cut) for w in W]
    sets['told'] = [('new', w, 2048, 5, 0.03, not BAD, {}) for w in W]
    flat = [(k, a) for k, v in sets.items() for a in v]
    flat.sort(key=lambda t: t[1][0] != 'old')                                       # the slow ones first
    with Pool() as p: res = p.map(job, [a for _, a in flat], chunksize=1)
    R = {k: [r for (q, _), r in zip(flat, res) if q == k] for k in sets}
    n = lambda k: sum(r['right'] for r in R[k])
    mean = lambda k, f: float(np.mean([r[f] for r in R[k]]))
    for k in R:
        cov = '' if R[k][0]['cov'] is None else f"  coverage {mean(k, 'cov'):.3f}"
        print(f"{str(k):16s} right count {n(k):2d} of {len(R[k])}  recovery error {mean(k, 'rec'):.3f}  sorted right "
              f"{mean(k, 'acc'):.3f}  smallest Choi {min(r['choi'] for r in R[k]):+.1e}{cov}")
    print('numbers drawn:', many.tolist(), ' found:', [r['K'] for r in R['drawn']])
    m64, m128 = (('maps', 64), ('maps', 128)) if BAD else (('count', 64), ('count', 128))
    phys = R['choi'] if BAD else [r for k, v in R.items() if k != 'old' for r in v]
    covs = [mean(('count', S), 'cov') for S in (32, 64, 128, 512)]
    base = mean('clean', 'rec')
    out = dict(
        N1=all(n(('count', S)) >= 18 for S in (32, 64, 128, 512)), N2=n('drawn') >= 18,
        N3=mean(m128, 'rec') < 0.12 and mean(m64, 'rec') < 0.17, N4=min(r['choi'] for r in phys) >= -1e-9,
        N5=0.87 <= np.mean(covs) <= 0.93, N6=sum(r['right'] for r in R['count', 64][:8]) > n('old'),
        N7=n('silent') >= 18 and mean('silent', 'rec') > 1.25 * base and mean('told', 'rec') < 1.1 * base)
    for k, v in out.items(): print(k, 'HELD' if v else 'FAILED')
    print(f'{sum(out.values())} of {len(out)} held, {time.time() - t0:.0f} s; as recorded in NOISE-001.md:', out == RECORDED)
    return 0 if out == RECORDED else 1


if __name__ == '__main__': sys.exit(main())
