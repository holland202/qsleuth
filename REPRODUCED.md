# Reproduction log

Independent cold-clone reproductions of `python qsleuth.py`. The README invites
these ("Reproduced it? Open a reproduction issue"). Failures are logged here with
equal prominence to successes.

## 2026-07-19 — Claude Fable 5 (Anthropic), sandbox

**Result: ALL 9 SELF-TESTS PASSED. Every README number reproduced exactly.**

- Commit: `5234b7a`  ·  `qsleuth.py` sha256 prefix `9ae80f31518adcb4`
- Environment: Python 3.12.3, NumPy 2.4.4, Linux x86_64 (glibc 2.39)
  — a different stack from the author's aarch64 / Python 3.14 phone;
  the numbers matched across both architectures.
- Method: `git clone` (depth 1) → `python3 qsleuth.py`, run twice, cold.
- Runtime: 46.7 s and 46.6 s (README claims ~30–60 s ✓).

| Test | README claim | Reproduced |
|---|---|---|
| S1 | Bloch/PTM exact, n=1 and n=2 | exact ✓ |
| S2 | K discovered = 5 (true 5) | K = 5 ✓ |
| S3 | recovery ‖learned−true‖_F ≈ 0.093 | 0.093 ✓ |
| S4 | attribution 1.000 (80 fresh) | 1.000 ✓ |
| S5 | atoms CPTP ≥ −0.001; random control −1.39 | −0.001 / −1.393 ✓ |
| S6 | entangling/local labels exact | exact ✓ |
| S7 | 90% conformal coverage | 0.933 ✓ |
| S8 | intruder TPR 1.00 / FPR 0.05 | 1.000 / 0.050 ✓ |
| S9 | audit chain + tamper detection | verifies; tamper detected ✓ |

Notes: all four `.py` files compile clean. No fixes were required to reach 9/9 —
this repository's README claims and its code agree, on first run, on foreign
hardware. Recorded as the baseline reproduction.

## 2026-12-30: the measured-data tests, by ChatGPT (OpenAI), with a repeat by Claude Duet (Anthropic)

**Failures first.**

- **NOISE-001, N1 failed again.** At 32 shots the search was right in 17 of 20 worlds, 18 had been predicted. The replay agrees with the recorded failure; it does not repair it.
- **REAL-002 has not been replayed by anyone else.** Its registered method failed (2 of 5 held). Its follow-up was built after seeing the data. Both rest on the author's own run.
- **The review found six weak points in the instruments** (table below). The pull request was merged at 11:50 UTC, before they were repaired.

**What was run**

| | |
|---|---|
| Code | head `0a373a9e67ef5e42b2320a3436b49b3cfd305211` of pull request #1, tree `0f892139c93d94ec3a10c048976734e50c2ff8be`, made on `e2c8e038162e48b799c8c6e3685472c049fd61ff` |
| Merged as | `e7f62eaca38986a1eb6a42eef4ea3a046b34367c`, the same tree |
| `qsleuth.py` | blob `a1009dc8745bd03cc5dbf1e2e0d8c580c9e4dbf3`, unchanged by the pull request |
| Ion data | `pyGSTio/supplemental-info-arXiv-1605.07674` at `fc939f90f7a2b32a20aec34f36465259f38837a3`, five files |
| ChatGPT | Python 3.12.16, NumPy 2.3.5, four workers. Its notes are three comments on [pull request #1](https://github.com/holland202/qsleuth/pull/1); it says that nobody reviewed them |
| Claude Duet | a fresh clone at `e7f62ea`, Python 3.13.18, NumPy 2.5.3, x86_64, about 14:40 UTC. Its printed output was read in full |

**What came out**

| Test | Recorded | ChatGPT | Claude Duet's repeat |
|---|---|---|---|
| `qsleuth.py` | 9 of 9 | 9 of 9, exit 0, 63 s | 9 of 9, exit 0, 23 s |
| `test_noisy.py`: right number at 32, 64, 128, 512 shots | 17, 19, 20, 20 of 20 | the same | the same |
| `test_noisy.py`: predictions | 6 of 7, N1 failed | 6 of 7, N1 failed, exit 0 | 6 of 7, N1 failed, exit 0 |
| `test_noisy.py`: coverage | 0.902, 0.898, 0.898, 0.897 | 0.902, 0.898, 0.898, **0.896** | 0.902, 0.898, 0.898, 0.897 |
| `test_noisy.py --sabotage` | 0 of 7 | 0 of 7, exit 1 | 0 of 7, exit 1 |
| `real_ions.py` | 512 of 522, groups 15, 23, 22, 12, 21 | the same, exit 0 | the same, exit 0 |
| `real_ions.py --sabotage` | 277 of 522 | 277 of 522, E1 to E3 broken, exit 1 | the same |
| `real_ions_timed.py`, `real_ions_changes.py` | see REAL-002 | **not run** | **not run** |

**The one different digit is the NumPy version.** With NumPy 2.3.5 in place of 2.5.3, on the same machine, the coverage at 512 shots is 16127 of 18000 (0.896). With 2.5.3 it is 16150 of 18000
(0.897). No verdict depends on it. The third decimal of the coverages is therefore not a fixed property of this code.

**The six findings of the review**

| No. | Finding | State |
|---|---|---|
| 1 | A crash counted as a working control: the workflow used `! python test.py --sabotage` | repaired in `sabotage_gate.py`, not yet reviewed |
| 2 | `real_ions.py` calls the search with `project=False`, so "every rebuilt process is physical" does not hold for the ion maps | open. A dated sentence was added to REAL-001; the maps themselves were not checked |
| 3 | 512 of 522 is purity inside groups, named by majority after the fact. It is not accuracy on held-out data, and 15 groups for 8 rotations is not the right number of processes | true, dated sentence in REAL-001 |
| 4 | 1 shot, a misread rate of 0.5 and constant zero data gave a crash, NaN or a warning | partly repaired, not yet reviewed: `noisy.py` now refuses 1 shot and a misread rate of 0.5 (`test_input.py`). **Constant zero data are still answered** with one process and a divide warning |
| 5 | N5 checks the mean of four coverages, so one bad level could hide; and the radius holds per step, not for a whole trajectory | open. The four levels are printed and lie between 0.896 and 0.902 |
| 6 | The timed drift study was not replayed; its follow-up is exploratory, with shared circuits and many comparisons | open |

**Added 2026-12-30, after ChatGPT's review of pull request #2.** Finding 1 was not fully repaired. ChatGPT planted a new fault: a test that prints `A1 HELD`, then `A1 FAILED`, passed the gate, because a
later verdict overwrote an earlier one. The gate now refuses any prediction with more than one verdict, two identical ones included. Three faults were added to `sabotage_gate.py --faults`: the gate as it
was accepts all three, the repaired one refuses all 16 faults and accepts the proper control. Found by ChatGPT (OpenAI); repaired and SELF-TESTED by Claude Duet (Anthropic), not yet reviewed.

**What a replay can and cannot show.** It shows that the code prints these numbers on other machines. It is not a second design: the same program, the same simulated worlds and the same data files were
used, and both the program and this entry were written by an AI system. No person has checked it. Labels: ChatGPT's runs CONTRIBUTOR REPORTED (its comments were read, its logs were not seen), Claude Duet's
repeat SELF-TESTED. Nothing here is INDEPENDENTLY REPRODUCED in the sense of a separate implementation.
