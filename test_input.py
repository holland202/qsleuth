"""Bad data has to be refused, not answered. python test_input.py [--sabotage]

Before 2026-12-30 noisy.py answered with a number of processes for values of 5, for 0 shots, for -5 shots and for trajectories
of a single state. --sabotage switches the checks off; then every refusal has to be missing."""
import sys
import warnings

import numpy as np

import test_shift as W
from noisy import NoisySleuth
from qsleuth import Bloch
from switching import SwitchSleuth

BAD = '--sabotage' in sys.argv


def main():
    warnings.simplefilter('ignore')
    if BAD: NoisySleuth._checked = lambda self, X, what, states=1: np.asarray(X, float)
    B, _, _, T = W.world('loss', 3, 512, 2, n=60); few = dict(starts=2, shift=True)
    fit = lambda t, shots=512, b=B, **o: NoisySleuth(b, shots, **{**few, **o}).fit(t)
    good = NoisySleuth(B, 512, **few).fit(T); hole = T.copy(); hole[3, 2, 1] = np.nan; far = T.copy(); far[3, 2, 1] = np.inf; edge = T.copy(); edge[3, 2, 1] = 1.02
    cases = {
        'a missing value': lambda: fit(hole), 'an infinite value': lambda: fit(far), 'one value of 1.02': lambda: fit(edge), 'percentages, not averages': lambda: fit(T * 100),
        'only one state': lambda: fit(T[:, :1]), 'no trajectories': lambda: fit(T[:0]), 'the wrong number of qubits': lambda: fit(T, b=Bloch(1)), 'a flat list': lambda: fit(T[0]),
        'misfit of a missing value': lambda: good.misfit(hole), 'attribute with a value of 1.02': lambda: good.attribute(edge[3]), 'error radii with a value of 1.02': lambda: good.calibrate(edge),
        'switching with a value of 1.02': lambda: SwitchSleuth(B, 512, starts=2).fit(edge)}
    if not BAD: cases.update({
        '0 shots': lambda: fit(T, 0), '-5 shots': lambda: fit(T, -5), '1 shot': lambda: fit(T, 1), 'shots not a number': lambda: fit(T, float('nan')), 'misread 0.5': lambda: fit(T, misread=0.5),
        'fewer trajectories than a group needs': lambda: fit(T[:3]), 'before and after of different length': lambda: good.fit_pairs(T[:, :-1], T[:, 2:]), 'a negative price': lambda: SwitchSleuth(B, 512, price=-1)})
    held = {}
    for name, f in cases.items():
        try: f(); held[name] = False
        except ValueError as e: held[name] = any(w in str(e) for w in ('expected', 'at least', 'missing', 'between', 'match', 'chance', 'costs'))
        except Exception: held[name] = False
    held['good data still give the answer'] = good.K == 2
    for i, (k, v) in enumerate(held.items(), 1): print(f"I{i}: {'HELD' if v else 'FAILED'}   {k}")
    print(f'{sum(held.values())} of {len(held)} held')
    return 0 if all(held.values()) else 1


if __name__ == '__main__': sys.exit(main())
