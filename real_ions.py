"""QSLEUTH on real measurements: Sandia's trapped-ion runs of 2014 and 2015, with the gate names hidden.

    python real_ions.py [folder with the data files] [--sabotage]

Without a folder the files are fetched once into ./ion_data (about 0.6 MB). The data belong to Blume-Kohout et al.,
"Demonstration of qubit operations below a rigorous fault tolerance threshold with gate set tomography",
Nature Communications 8, 14485 (2017), arXiv:1605.07674. They are not part of this repository.

One unit is one gate sequence repeated L times: six start states and what became of each. The search sees only these
numbers. Afterwards its groups are compared with the rotation that each sequence should have been.
"""
import os, re, sys, urllib.request
from collections import Counter
os.environ.setdefault('OPENBLAS_NUM_THREADS', '2')
import numpy as np
from qsleuth import Bloch
from noisy import NoisySleuth

URL = 'https://raw.githubusercontent.com/pyGSTio/supplemental-info-arXiv-1605.07674/fc939f90f7a2b32a20aec34f36465259f38837a3/ExperimentalData/'
RUNS = ['2014_12_02-GSTCompensatedDrift_randomized_condensed.txt', '2015_02_09-GSTCompensatedDrift_condensed.txt',
        '2015_03_02-GST_condensed.txt', '2015_03_19-GSTBest_condensed.txt', '2015_03_30-GST_BB1_XYXY_8192_condensed.txt']
GATE = {'Gi': np.eye(3), 'Gx': np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]]),
        'Gy': np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0.]])}
ENDS = ['', 'Gx', 'Gy', 'GxGx', 'GxGxGx', 'GyGyGy']          # the short sequences that prepare a state or read it out


def rotation(s):
    R = np.eye(3)
    for g in re.findall('G[ixy]', s): R = GATE[g] @ R
    return R


READ = np.array([rotation(e)[2] for e in ENDS])              # which component of the state each readout looks at


def read(path):
    counts = {}
    for line in open(path):
        if line.strip() and not line.startswith('#'):
            a = line.split(); counts[a[0].replace('{}', '')] = (float(a[1]), float(a[2]))
    return counts


def units(counts):
    """All sequences for which the six start states and the six readouts were measured. Equal gate strings count once."""
    unfold = lambda s: re.sub(r'\(([^()]*)\)\^(\d+)', lambda m: m[1] * int(m[2]), s)
    full = {unfold(k): v for k, v in counts.items()}
    state = lambda s: np.linalg.lstsq(READ, np.array([1 - 2 * full[s + e][0] / full[s + e][1] for e in ENDS]), rcond=None)[0]
    X = np.array([state(p) for p in ENDS]); out = {}
    named = [(m[1], int(m[2])) for k in counts for m in re.finditer(r'\(([^()]*)\)\^(\d+)', k)]
    for g, L in dict.fromkeys(named + [(g, 2 ** k) for g in GATE for k in range(14)]):
        s = g * L
        if s in out or any(p + s + e not in full for p in ENDS for e in ENDS): continue
        out[s] = dict(name=f'({g})^{L}', gates=len(s) // 2, X=X, Y=np.array([state(p + s) for p in ENDS]),
                      shots=2 * np.mean([full[p + s + e][1] for p in ENDS for e in ENDS]),
                      ideal=np.round(np.linalg.matrix_power(rotation(g), L)))
    return list(out.values())


def search(U):
    s = NoisySleuth(Bloch(1), np.mean([u['shots'] for u in U]), K0=min(30, len(U) // 2), starts=30, least=1, project=False)
    return s.fit_pairs([u['X'] for u in U], [u['Y'] for u in U])


def angle(M):
    u, _, v = np.linalg.svd(M); R = u @ np.diag([1, 1, np.linalg.det(u @ v)]) @ v
    return np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)))


def report(label, U, show=False):
    s = search(U); key = [tuple(u['ideal'].ravel()) for u in U]; same = odd = hardware = near = 0; seen = set()
    for k in range(s.K):
        members = [i for i in range(len(U)) if s.groups[i] == k]
        main = Counter(key[i] for i in members).most_common(1)[0][0]; off = np.linalg.norm(s.atoms[k] - np.reshape(main, (3, 3)))
        near += off < 0.3; seen |= {main} if off < 0.3 else set()
        for i in members:
            M = np.linalg.lstsq(U[i]['X'], U[i]['Y'], rcond=None)[0].T
            to_ideal, to_group = np.linalg.norm(M - U[i]['ideal']), np.linalg.norm(M - s.atoms[k])
            if key[i] == main: same += 1
            else:
                odd += 1; hardware += to_group < np.linalg.norm(U[i]['ideal'] - np.reshape(main, (3, 3))) / 3
                if show: print(f"      {U[i]['name']:14s} should turn by {angle(U[i]['ideal']):3.0f} degrees, turned by "
                               f"{angle(M):3.0f}; {to_ideal:.2f} from its ideal, {to_group:.2f} from its group")
        if show and off >= 0.3:
            print(f"      group of {len(members)}, {off:.2f} from any ideal rotation it should be, {min(U[i]['gates'] for i in members)} "
                  f"to {max(U[i]['gates'] for i in members)} gates long")
    print(f"{label}: {len(U)} sequences, {len(set(key))} ideal rotations, {s.K} groups; {near} groups lie within 0.3 of an ideal "
          f"rotation and cover {len(seen)} of them; {same} sequences sit with their own kind, {odd} do not, {hardware} of these "
          f"did what their group did, whatever their name says")
    return dict(units=len(U), ideal=len(set(key)), K=s.K, near=near, seen=len(seen), same=same, odd=odd, hardware=hardware)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]; folder = args[0] if args else 'ion_data'; bad = '--sabotage' in sys.argv
    os.makedirs(folder, exist_ok=True); R = []
    for f in RUNS:
        p = os.path.join(folder, f)
        if not os.path.exists(p): urllib.request.urlretrieve(URL + f, p)
        U = units(read(p))
        if bad:                                               # planted fault: every result belongs to another start state
            r = np.random.default_rng(0)
            for u in U: u['Y'] = u['Y'][r.permutation(6)]
        R.append(report(f[:10], U, show='--show' in sys.argv))
        if f == RUNS[0] and not bad:
            print('   the idle gate of this run, repeats and degrees turned:', ', '.join(
                f"{u['gates']}: {angle(np.linalg.lstsq(u['X'], u['Y'], rcond=None)[0].T):.0f}" for u in sorted(U, key=lambda u: u['gates'])
                if set(re.findall('G[ixy]', u['name'])) == {'Gi'}))
    tot = {k: sum(r[k] for r in R) for k in R[0]}
    print(f"all runs: {tot['same']} of {tot['units']} with their own kind, {tot['odd']} elsewhere, {tot['hardware']} of these did what their group did")
    ok = dict(E1=tot['same'] >= 0.95 * tot['units'], E2=tot['hardware'] == tot['odd'],
              E3=R[-1]['near'] == R[-1]['seen'] == R[-1]['ideal'])
    for k, v in ok.items(): print(k, 'HOLDS' if v else 'BROKEN')
    return 0 if all(ok.values()) else 1


if __name__ == '__main__': sys.exit(main())
