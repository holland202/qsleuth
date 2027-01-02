"""QSLEUTH on a superconducting qubit: three gates and a measurement in the middle of the circuit, names hidden.

    python real_transmon.py [folder with 2103.03008.zip] [--sabotage] [--mock]

Without a folder the file is fetched once into ./transmon_data (0.25 MB). The data belong to Rudinger et al., "Characterizing
mid-circuit measurements on a superconducting qubit using gate set tomography", arXiv:2103.03008,
doi:10.5281/zenodo.5146074, CC BY 4.0. They are not part of this repository.

One unit is one process at one waiting time: six start states and what became of each. The processes are an idle step, two
quarter turns and a measurement whose result is ignored. The waiting time follows the measurement. The search sees only
the states. --mock runs the same evaluation on invented data (no pull in the gates, a pull of 0.04 in the measurement).
"""
import hashlib, os, re, sys, urllib.request, zipfile
from collections import Counter
os.environ.setdefault('OPENBLAS_NUM_THREADS', '2')
import numpy as np
from qsleuth import Bloch
from noisy import NoisySleuth
from real_ions import ENDS, GATE, READ, rotation

URL, MD5 = 'https://zenodo.org/api/records/5146074/files/2103.03008.zip/content', '051eaf6d854425618260796b82f25c98'
INSIDE = '2103.03008/data/PD192v1_QILGST_Q3_ZeroDrive_200515-final.txt'
KINDS = ['Gi', 'Gx', 'Gy', 'Iz']
IDEAL = {**GATE, 'Iz': np.diag([0, 0, 1.])}
LONG, SHORT = 1020, 700
RECORDED = dict(V1=True, V2=True, V3=True, V4=True, V5=True)


def read(path):
    """waiting time -> circuit -> (count of 0, count of 1); after a measurement in the middle its result is summed over."""
    lines = zipfile.ZipFile(path).read(INSIDE).decode().split('\n'); head = [h.strip() for h in lines[0].split('=')[1].split(',')]
    out = {}
    for line in lines[1:]:
        a = line.split()
        if not a: continue
        c = a[0].replace('{}', '').replace('(', '').replace(')', '')
        for h, v in zip(head, a[1:]):
            delay, what, _ = h.split(' ')
            if ('Iz' in c) != (':' in what) or not re.fullmatch(r'[0-9.]+', v): continue
            n = out.setdefault(int(delay[6:]), {}).setdefault(c, [0, 0]); n[int(what[-1])] += float(v)
    return out


def units(data):
    out = []
    for d, full in sorted(data.items()):
        state = lambda s: np.linalg.lstsq(READ, np.array([(full[s + e][0] - full[s + e][1]) / sum(full[s + e]) for e in ENDS]), rcond=None)[0]
        X = np.array([state(p) for p in ENDS])
        for g in KINDS:
            out.append(dict(kind=g, delay=d, X=X, Y=np.array([state(p + g) for p in ENDS]), shots=2 * np.mean([sum(full[p + g + e]) for p in ENDS for e in ENDS])))
    return out


def mock(shots=1024):
    r = np.random.default_rng(3); data = {}
    for d in range(500, 2021, 40):
        full = data[d] = {}
        for p in ENDS:
            for g in [''] + KINDS:
                s = rotation(p)[:, 2] * 0.95; s = s if not g else IDEAL[g] @ s * 0.99 + (np.array([0, 0, 0.04]) if g == 'Iz' else 0)
                if g == 'Iz' and d < 900: s = np.array([[0.7, 0, 0.7], [0, 1, 0], [-0.7, 0, 0.7]]) @ s
                for e, w in zip(ENDS, READ):
                    n0 = r.binomial(shots, (1 + w @ s) / 2); full.setdefault(p + g + e, [n0, shots - n0])
    return data


def search(U, shift):
    s = NoisySleuth(Bloch(1), np.mean([u['shots'] for u in U]), K0=min(30, len(U) // 2), starts=30, least=1, project=False, shift=shift)
    X, Y = [u['X'] for u in U], [u['Y'] for u in U]
    s.fit_pairs(X, Y); s.fits = s.misfit_pairs(X, Y).mean(1)
    return s


def groups(s, U):
    return [Counter(u['kind'] for u, g in zip(U, s.groups) if g == k) for k in range(s.K)]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]; folder = args[0] if args else 'transmon_data'; bad = '--sabotage' in sys.argv
    if '--mock' in sys.argv: data = mock()
    else:
        os.makedirs(folder, exist_ok=True); p = os.path.join(folder, '2103.03008.zip')
        if not os.path.exists(p): urllib.request.urlretrieve(URL, p)
        assert hashlib.md5(open(p, 'rb').read()).hexdigest() == MD5, 'not the published file'
        data = read(p)
    U = units(data); kind = np.array([u['kind'] for u in U]); wait = np.array([u['delay'] for u in U])
    if bad:                                                       # planted fault: the results belong to other start states
        r = np.random.default_rng(0)
        for u in U: u['Y'] = u['Y'][r.permutation(6)]
    late = [u for u in U if u['delay'] >= LONG]; lk = np.array([u['kind'] for u in late])
    on, off = search(late, True), search(late, False)
    G = groups(on, late); same = sum(max(g.values()) for g in G)
    print(f'{len(U)} units at {len(data)} waiting times, {U[0]["shots"]:.0f} shots behind every value; {len(late)} units from {LONG} ns')
    print(f'from {LONG} ns: {on.K} groups with the pull, {off.K} without;', 'groups:', ', '.join(' + '.join(f'{n} {k}' for k, n in g.items()) for g in G))
    pull = {}
    for g in KINDS:                                               # the largest group of each kind
        k = max(range(on.K), key=lambda k: G[k][g]); pull[g] = on.atoms[k][:, 3]
        print(f'   {g}: pull x {pull[g][0]:+.4f} y {pull[g][1]:+.4f} z {pull[g][2]:+.4f}   misfit with it {on.fits[lk == g].mean():.2f}, without {off.fits[lk == g].mean():.2f}')
    whole = search(U, True); main_iz = Counter(whole.groups[(kind == 'Iz') & (wait >= LONG)]).most_common(1)[0][0]
    early = whole.groups[(kind == 'Iz') & (wait <= SHORT)]
    print(f'all waiting times: {whole.K} groups; measurements up to {SHORT} ns outside the group of the late ones: {np.sum(early != main_iz)} of {len(early)}')
    first = [int(d) for d in sorted(set(wait)) if whole.groups[(kind == 'Iz') & (wait == d)][0] == main_iz]
    print('   waiting times at which the measurement is in that group:', first)
    m = lambda s, g: s.fits[lk == g].mean()
    out = dict(
        V1=same >= 0.95 * len(late) and 4 <= on.K <= 6,
        V2=0.02 <= pull['Iz'][2] <= 0.07 and all(np.linalg.norm(pull[g]) < 0.015 for g in KINDS[:3]),
        V3=m(off, 'Iz') >= 1.5 * m(on, 'Iz') and all(m(off, g) <= 1.1 * m(on, g) for g in KINDS[:3]),
        V4=np.sum(early != main_iz) >= 0.8 * len(early),
        V5=all(m(on, g) <= 1.3 for g in KINDS))
    for k, v in out.items(): print(f"{k}: {'HELD' if v else 'FAILED'}")
    return 0 if {k: bool(v) for k, v in out.items()} == RECORDED else 1


if __name__ == '__main__': sys.exit(main())
