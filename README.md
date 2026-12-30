# QSLEUTH — the quantum process detective

![self-tests](https://img.shields.io/badge/self--tests-9%2F9_passing-brightgreen)
![python](https://img.shields.io/badge/python-3.11%2B-blue)
![deps](https://img.shields.io/badge/dependencies-numpy_only-success)
![runs on](https://img.shields.io/badge/runs_on-an_Android_phone-orange)
![physicality](https://img.shields.io/badge/reconstructions-CPTP--certified-9cf)
![license](https://img.shields.io/badge/license-MIT-lightgrey)

**Hand it raw state trajectories from unknown quantum processes. It tells
you how many processes there are, reconstructs each one, PROVES each
reconstruction is physical, attributes every trajectory, flags intruders,
guarantees its error bars, and writes a tamper-evident audit of it all.**

![QSLEUTH](assets/qsleuth_hero.png)

**Watch it solve a case** — six trajectories of unknown origin, analyzed
and attributed live (every number in the verdict is computed, K discovered
= 3 exactly, attribution 6/6, all atoms CPTP):

![animated case file](assets/qsleuth_case.gif)

Regenerate it yourself: `python make_gif.py` (matplotlib + pillow).

## What it does (all of it verified by `python qsleuth.py`)

1. **Discovers K** — how many distinct processes generated the data
   (validation-residual model selection + ghost-prune + duplicate-merge).
2. **Reconstructs each process** as an explicit channel matrix you can
   read (EM with k-means++-style seeding, closed-form ridge M-steps).
3. **Proves physicality** — every reconstruction is Choi-certified
   completely positive. A random matrix fails this test at −1.4;
   QSLEUTH's atoms pass at ≥ −0.001.
   *(Added 2026-12-30: this holds for exact states. With averages over
   64 shots the atoms of `QSleuth.fit` fall to −0.55. For measured data
   use `noisy.py`, which keeps every atom physical.)*
4. **Attributes** every trajectory to its generating process.
5. **Reads entanglement** — labels each recovered process
   entangling vs local, exactly (Peres–Horodeciki witness).
6. **Guarantees uncertainty** — split-conformal error bars with
   distribution-free 90% coverage, radii that shrink along the
   trajectory as evidence accumulates.
7. **Flags intruders** — trajectories from processes it has never seen,
   via max-exceedance of the certified radii.
8. **Audits itself** — SHA-256 hash-chained record of every conclusion;
   flip one byte and verification fails.

## 60 seconds on your phone

```bash
pkg install -y python python-numpy git   # Termux
git clone https://github.com/holland202/qsleuth && cd qsleuth
python qsleuth.py    # 9 registered self-tests, ~30-60 s
python demo.py       # the narrated case file
```

## The numbers (registered before running; printed by the code)

| Test | Claim | Result |
|---|---|---|
| S1 | Bloch/PTM machinery exact (n=1 and n=2) | err < 1e-9 ✅ |
| S2 | Discovers K=5 among candidates 1–8 | K=5 ✅ |
| S3 | Recovery ‖learned−true‖_F | mean 0.093 ✅ |
| S4 | Attribution on 80 fresh trajectories | 1.000 ✅ |
| S5 | Every atom CPTP (random control −1.39) | ≥ −0.001 ✅ |
| S6 | Entangling/local labels | exact ✅ |
| S7 | 90% conformal coverage | 0.933 ✅ |
| S8 | Intruder gate | TPR 1.00 / FPR 0.05 ✅ |
| S9 | Audit chain + tamper detection | ✅ |

## Measured data (added 2026-12-30)

`qsleuth.py` needs exact states. `noisy.py` works with averages over a
known number of shots:

```python
from qsleuth import Bloch
from noisy import NoisySleuth
s = NoisySleuth(Bloch(2), shots=128).fit(trajectories)
s.K, s.atoms, s.choi_min
```

| Test | What | Result |
|---|---|---|
| [NOISE-001](NOISE-001.md) | simulated, 5 hidden processes, right number found | 17, 19, 20, 20 of 20 worlds at 32, 64, 128, 512 shots; 6 of 7 registered predictions held, the one for 32 shots failed |
| [REAL-001](REAL-001.md) | five real trapped-ion runs, gate names hidden | 512 of 522 sequences grouped with their own kind; the other ten were the hardware doing something else |
| [REAL-002](REAL-002.md) | real time-stamped runs: does it notice change? | the registered method failed (2 of 5 held); a simpler check of each sequence works, but still needs unseen data |
| [SHIFT-001](SHIFT-001.md) | simulated, processes that lose energy | right number in 20 of 20 worlds with `shift=True`, in 0 of 20 without; 8 of 8 registered predictions held |
| [REAL-003](REAL-003.md) | a real superconducting qubit, names hidden | 104 of 104 units with their own kind; the energy loss of the measurement comes out as 0.038, the published map says 0.036; 5 of 5 held |
| [SWITCH-001](SWITCH-001.md) | simulated, processes that change on the way (`switching.py`) | right number in 20 of 20 worlds in each of four settings, 99.5 to 100 percent of the steps right; one process with a strong memory still looks like several, and only the misfit shows it; 7 of 7 held |

**Does your hardware lose energy? Then use `shift=True`.** `qsleuth.py`, and `noisy.py` by default, describe a process by a
matrix alone. Such a process leaves the fully mixed state where it is. A qubit that relaxes toward its ground state does not
do that, and without the extra column the search finds too many processes. `s.misfit(fresh_trajectories)` says whether the
result explains the data: about 1 is shot noise, well above 1 means that something is missing.

**Does something change during a trajectory?** Then every kind of change looks like one more process. `SwitchSleuth` in
`switching.py` says which process acted in every single step (`s.path`).

**Bad data are refused.** Missing values, values outside −1 to 1, a wrong shape or no shots end in a `ValueError`
(`test_input.py`). Before 2026-12-30 `noisy.py` answered such data with a number of processes.

## Honest scope — read before hyping

- Distances use **superfidelity** (exact Uhlmann fidelity at 1 qubit,
  a rigorous computable bound above that) — named honestly throughout.
- This is **classical analysis of quantum-information structures**:
  no quantum hardware, no quantum-advantage claim.
- It assumes you have state estimates (e.g., from a simulator or a
  tomography pipeline). Plugging into real experimental pipelines is
  future work. *(2026-12-30: a first step is done, see "Measured data".
  Still one qubit only on real data.)* *(Also 2026-12-30: all of the above
  assumes processes without energy loss, which was not said here before.
  See `shift=True` under "Measured data".)*
- Useful today for: teaching quantum channels, debugging
  simulators/noise models, a strong verified baseline for channel- and
  Hamiltonian-learning research, and edge/embedded analysis — the whole
  suite runs on a phone in ~30 s.

## Lineage

Built in the open as part of the QUASAR program
(github.com/holland202/quasar), where negative results are published
with the positives. Two bugs in this very tool were caught by its own
registered tests before release (a Choi transpose convention and a
mismatched-index seed); the fixes and the catches are part of the record.

## Reproduced it?

Open a [reproduction issue](../../issues/new?template=reproduction.md)
with your `python qsleuth.py` output and timings. Failures are as
valuable as successes.

## License

MIT — see LICENSE.
