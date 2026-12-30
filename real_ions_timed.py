"""REAL-002: does the blind search notice that a process changes during the run?

    python real_ions_timed.py <unpacked folder of doi:10.5281/zenodo.4033077>
"""
import os, sys
import numpy as np
import real_ions as ri

PARTS = 4


def read(path, order=None):
    """circuit -> outcomes (0 or 1) in the order of time; order = a random generator puts them in random order."""
    out, name = {}, None
    for line in open(path):
        if line.startswith('outcomes:'):
            v = np.array(line.split()[1:], int); out[name] = v if order is None else order.permutation(v)
        elif line.strip() and not line.startswith(('#', 'times:', 'repetitions:')): name = line.split()[0].replace('{}', '')
    return out


def slices(shots):
    """Units of all parts; every unit carries its part."""
    U = []
    for p in range(PARTS):
        cut = {k: np.array_split(v, PARTS)[p] for k, v in shots.items()}
        for u in ri.units({k: (float(v.sum()), float(len(v))) for k, v in cut.items()}): U.append(dict(u, part=p))
    return U


def moved(U):
    s = ri.search(U); where = {}
    for u, g in zip(U, s.groups): where.setdefault(u['name'], {})[u['part']] = int(g)
    gates = {u['name']: u['gates'] for u in U}
    return {n: (gates[n], len(set(w.values())) > 1, [w.get(p) for p in range(PARTS)]) for n, w in where.items()}, s.K


def main():
    base = sys.argv[1]; R = {}; whole = {}
    for run in (1, 2):
        path = os.path.join(base, f'gst/experiment/data/{run}/data/dataset.txt'); shots = read(path)
        whole[run] = ri.report(f'run {run}, all shots', ri.units({k: (float(v.sum()), float(len(v))) for k, v in shots.items()}))
        for kind, data in (('real', shots), ('control', read(path, np.random.default_rng(run)))):
            m, K = moved(slices(data)); R[run, kind] = m
            print(f"run {run}, {kind}: {len(m)} sequences in {PARTS} parts, {K} groups, {sum(v[1] for v in m.values())} sequences move"
                  f" ({100 * np.mean([v[1] for v in m.values()]):.1f} percent)")
        m = R[run, 'real']
        for g in ('Gi', 'Gx', 'Gy'):
            print(f"   {g} alone, repeats and groups of the four parts:",
                  '; '.join(f"{v[0]}: {''.join(chr(97 + sorted(set(v[2])).index(x)) for x in v[2])}" for v in sorted(v for n, v in m.items() if n.startswith(f'({g})^'))))
    share = lambda m, longest=10 ** 9: np.mean([v[1] for v in m.values() if v[0] <= longest])
    first = lambda m, g: min([v[0] for n, v in m.items() if n.startswith(f'({g})^') and v[1]], default=10 ** 9)
    top = max(v[0] for v in R[1, 'real'].values()); a, b, ca, cb = share(R[1, 'real']), share(R[2, 'real'], top), share(R[1, 'control']), share(R[2, 'control'])
    print(f"share that moves: run 1 {a:.3f} (control {ca:.3f}), run 2 up to {top} gates {b:.3f} (control, all lengths {cb:.3f})")
    print('first repeats at which a gate alone moves in run 1:', {g: first(R[1, 'real'], g) for g in ('Gi', 'Gx', 'Gy')})
    ok = dict(T1=all((w['same'] + w['hardware']) >= 0.95 * w['units'] for w in whole.values()), T2=a >= 0.10 and a >= 3 * ca,
              T3=b < a / 2, T4=max(ca, cb) <= 0.05, T5=first(R[1, 'real'], 'Gi') < min(first(R[1, 'real'], 'Gx'), first(R[1, 'real'], 'Gy')))
    for k, v in ok.items(): print(k, 'HELD' if v else 'FAILED')
    return 0 if all(ok.values()) else 1


if __name__ == '__main__': sys.exit(main())
