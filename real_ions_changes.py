"""Did one process hold for the whole run? Follow-up to REAL-002, exploratory: the data had been seen before.

    python real_ions_changes.py <unpacked folder of doi:10.5281/zenodo.4033077> [--sabotage]

Every sequence is judged on its own. Its shots are cut into 6 parts in the order of time, and the states after the
sequence are compared between the parts. The yardstick is the same number after the shots of each circuit were put in
random order, 300 times over: if nothing changed in time, the true order is one of these orders like any other.
--sabotage puts the shots of the real run in random order first. Then nothing may be found.
"""
import os, re, sys
import numpy as np
import real_ions as ri
import real_ions_timed as rt

PARTS, ORDERS = 6, 300
STATE = np.linalg.pinv(ri.READ)                                                      # six readouts -> one state


def spread(ones, n):
    """ones[..., part, start, readout] = share of ones among n shots. How far the parts lie apart, in noise units."""
    c = 1 - 2 * ones; mean = c.mean(-3, keepdims=True); noise = np.maximum(1 - mean ** 2, 4 / n) / n
    y = np.einsum('ce,...e->...c', STATE, c); var = np.einsum('ce,...e->...c', STATE ** 2, noise)
    return ((y - y.mean(-3, keepdims=True)) ** 2 / var).sum((-1, -2, -3))


def changes(path, rng, shuffled=False):
    unfold = lambda s: re.sub(r'\(([^()]*)\)\^(\d+)', lambda m: m[1] * int(m[2]), s)
    shots = rt.read(path, np.random.default_rng(1) if shuffled else None); full = {unfold(k): v for k, v in shots.items()}; out = []
    for u in ri.units({k: (float(v.sum()), float(len(v))) for k, v in shots.items()}):
        g, k = re.match(r'\((.*)\)\^(\d+)', u['name']).groups()
        Z = [full[p + g * int(k) + e] for p in ri.ENDS for e in ri.ENDS]; n = min(map(len, Z)) // PARTS
        Z = np.array([z[:n * PARTS] for z in Z], float)
        cut = lambda A: np.moveaxis(A.reshape(len(A), 36, PARTS, n).mean(-1), 1, -1).reshape(len(A), PARTS, 6, 6)
        t = spread(cut(Z[None]), n)[0]; null = spread(cut(rng.permuted(np.repeat(Z[None], ORDERS, 0), axis=2)), n)
        out.append((g, u['gates'], (1 + (null >= t).sum()) / (ORDERS + 1), (t - null.mean()) / null.std()))
    return out


def main():
    base = sys.argv[1]; bad = '--sabotage' in sys.argv; rng = np.random.default_rng(3); found = {}
    for run in (1, 2):
        R = changes(os.path.join(base, f'gst/experiment/data/{run}/data/dataset.txt'), rng, bad)
        hit = lambda a, b: f"{sum(p < 0.01 for _, n, p, _ in R if a <= n < b)} of {sum(a <= n < b for _, n, _, _ in R)}"
        print(f"run {run}: {hit(0, 10 ** 9)} sequences changed during the run (p < 0.01, {0.01 * len(R):.1f} expected by chance); "
              f"under 100 gates {hit(0, 100)}, 100 to 999 {hit(100, 1000)}, from 1000 {hit(1000, 10 ** 9)}")
        for g in ('Gi', 'Gx', 'Gy'):
            print(f"   {g} alone, gates and strength of the change:", ', '.join(f'{n}: {z:.0f}' for h, n, _, z in sorted(R, key=lambda r: r[1]) if h == g))
        found[run] = np.mean([p < 0.01 for _, n, p, _ in R if n >= 1000]), np.mean([p < 0.01 for _, _, p, _ in R])
    ok = found[1][0] > 0.4 and found[2][1] < 0.05
    print('the first run changed, the second did not:', ok)
    return 0 if ok else 1


if __name__ == '__main__': sys.exit(main())
