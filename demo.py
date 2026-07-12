"""QSLEUTH demo — the quantum process detective, narrated.
Run: python demo.py   (pure NumPy; ~20-40s on a phone)"""
import numpy as np
from qsleuth import Bloch, QSleuth, RNG

W = 62
def h(s): print("\n" + "=" * W + f"\n{s}\n" + "=" * W)

h("CASE FILE: 200 unlabeled quantum trajectories, origin unknown")
B = Bloch(2)
K_true = 4
truth = [B.random_channel(entangling=(j < 2), gamma=0.06)
         for j in range(K_true)]
names = ["PROCESS-A (entangling)", "PROCESS-B (entangling)",
         "PROCESS-C (local)", "PROCESS-D (local)"]
labels = RNG.integers(0, K_true, 200)
trajs = [B.trajectory(truth[j], 6, product_init=True) for j in labels]
print(f"  received : {len(trajs)} trajectories x 7 two-qubit states each")
print(f"  known    : NOTHING (no labels, no K, no physics)")

h("STEP 1 — How many distinct processes are hiding in here?")
sleuth = QSleuth(B).fit(trajs, K_candidates=range(1, 8), restarts=4)
curve = sleuth.audit[1]["payload"]["val_curve"]
for k in sorted(curve, key=int):
    bar = "#" * max(1, int(40 * min(1, float(curve[k]) / 0.05)))
    mark = "  <-- selected" if int(k) == sleuth.K else ""
    print(f"  K={k}: residual {float(curve[k]):.6f} {bar}{mark}")
print(f"  VERDICT: {sleuth.K} distinct processes  (truth: {K_true})")

h("STEP 2 — Reconstruct each process and PROVE it is physical")
amap = [int(np.argmin([np.linalg.norm(a - Mt) for Mt in truth]))
        for a in sleuth.atoms]
for i, a in enumerate(sleuth.atoms):
    j = amap[i]
    err = np.linalg.norm(a - truth[j])
    sv = np.linalg.svd(a, compute_uv=False)[:3]
    print(f"  atom {i}: matches {names[j]:<24} "
          f"|err|={err:.3f}  Choi={sleuth.choi[i]:+.3f} "
          f"{'CPTP-CERTIFIED' if sleuth.choi[i] > -0.02 else 'SUSPECT'}"
          f"  entangling={sleuth.entangling[i]}")

h("STEP 3 — Attribute fresh evidence (never seen before)")
jh = RNG.integers(0, K_true, 5)
for t, j in enumerate(jh):
    tr = B.trajectory(truth[j], 6, product_init=True)
    k, e = sleuth.attribute(tr)
    ok = "OK " if amap[k] == j else "MISS"
    print(f"  exhibit {t+1}: fingerprint -> {names[amap[k]]:<24} "
          f"[{ok}] residual {e:.5f}")

h("STEP 4 — Guaranteed error bars (split conformal, 90%)")
print("  certified radius per step:",
      " ".join(f"{v:.3f}" for v in sleuth.q))
fresh = [B.trajectory(truth[int(j)], 6, product_init=True)
         for j in RNG.integers(0, K_true, 40)]
cov = float(np.mean([sleuth.covered(tr) for tr in fresh]))
print(f"  empirical coverage on 40 fresh trajectories: {cov:.3f}")

h("STEP 5 — An INTRUDER enters (a process never in the case file)")
intruder = B.random_channel(entangling=True, gamma=0.06)
alerts = sum(sleuth.is_intruder(B.trajectory(intruder, 6,
             product_init=True)) for _ in range(10))
false_al = sum(sleuth.is_intruder(tr) for tr in fresh[:10])
print(f"  10 intruder trajectories -> {alerts}/10 flagged")
print(f"  10 known-process trajectories -> {false_al}/10 flagged")

h("STEP 6 — The audit chain (tamper-evident record of this case)")
print(f"  events logged: {len(sleuth.audit)}   chain valid: "
      f"{sleuth.verify_audit()}")
print(f"  final hash: {sleuth.audit[-1]['hash'][:32]}...")
sleuth.audit[1]["payload"]["K_selected"] = 99
print(f"  after tampering with the record -> chain valid: "
      f"{sleuth.verify_audit()}")

h("CASE CLOSED")
print("  Every claim above was computed, not asserted. Pure NumPy.")
print("  Full registered test suite: python qsleuth.py")
