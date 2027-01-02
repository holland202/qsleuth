# NOISE-001: QSLEUTH on measured data

Status: RUN on 2026-12-30, 6 of 7 predictions held, **N1 failed**. SELF-TESTED, simulated data only.

**Question.** `QSleuth.fit` was built and tested on exact expectation values. An experiment returns averages over a
finite number of shots. Does the search still count the hidden processes, and are the rebuilt maps still physical?

**What was seen before this registration (exploratory, worlds 1 to 10).** `QSleuth.fit` found the right number in 3 of 3
worlds at 512 shots, 7 of 10 at 128, 3 of 7 at 64 and 0 of 3 at 32, and its smallest Choi eigenvalue fell to -0.58.
`noisy.py` was designed on worlds 1 to 5, where it was right in 20 of 20 runs at 2048, 128, 64 and 32 shots and in 2 of 5
at 16. The final version was then rechecked on worlds 1 to 10: right in 39 of 40 (it missed one process of world 2 at
32 shots). Its merging threshold (3.0) was chosen before those runs and not changed after them. The number of starting processes
and of starts was raised (from 10 and 6 to 20 and 12) after worlds 1 to 8 with eight processes: one of the eight stayed
wrong, because two of its processes lie only 0.86 apart (typical distance 2) and merging them costs 2.8 noise units.

**Confirming run.** `python test_noisy.py`, worlds 100 and up, never used before. Five processes, 260 trajectories of
seven states, unless stated.

| No. | Prediction | Fails if |
|---|---|---|
| N1 | the right number of processes at 32, 64, 128 and 512 shots | fewer than 18 of 20 worlds at any of them |
| N2 | the right number when it is drawn from 1 to 8, at 64 shots (52 trajectories per process) | fewer than 18 of 20 |
| N3 | mean recovery error below 0.12 at 128 shots and below 0.17 at 64 | either mean is above |
| N4 | every rebuilt map is physical | any smallest Choi eigenvalue below -1e-9 |
| N5 | the 90 percent error radius covers fresh data | mean coverage outside 0.87 to 0.93 |
| N6 | right more often than `QSleuth.fit` on the same data at 64 shots, 8 worlds | not more often |
| N7 | at 2048 shots, outcomes misread at 3 percent per qubit and not declared: the count stays right (18 of 20) and the error of the maps grows by at least a quarter; declaring the rate brings it back to within a tenth of the figure without misreads | any of the three |

**Can the test fail?** `--sabotage` plants one fault per prediction (threshold 30, no noise correction, no projection,
half the radius, and so on). Every prediction it targets has to fail.

**Known limits, not tested here.** One process must act for as long as all shots of a trajectory take. The shot count must
be known and the same for all values. Correlated readout errors, drift, and processes that lie close together are open.

Provenance: idea and direction by Chad Edward Holland; design, code and text by an AI system (Claude Duet, Anthropic).
Human review: not yet.

## Results (2026-12-30)

**The failure first.** N1 failed: at 32 shots the search was right in 17 of 20 worlds, and 18 had been predicted. In all
three misses it joined the closest pair of the world, 1.08 to 1.60 apart; every other pair was at least 2.0 apart.

| No. | Outcome | Measured |
|---|---|---|
| N1 | **FAILED** | right in 17, 19, 20 and 20 of 20 worlds at 32, 64, 128 and 512 shots |
| N2 | held | 18 of 20 |
| N3 | held | 0.109 at 128 shots, 0.151 at 64 |
| N4 | held | smallest Choi eigenvalue above 0 in every world |
| N5 | held | coverage 0.902, 0.898, 0.898, 0.897 |
| N6 | held | 8 worlds at 64 shots: `QSleuth.fit` was right in 3; its smallest Choi eigenvalue there was -0.55 |
| N7 | held | 20 of 20; error 0.043 without misreads, 0.060 with undeclared ones, 0.046 when declared |

The confirming run was made with `noisy.py` as registered (commit "NOISE-001 registered"). Afterwards the real data
showed that a fixed merging threshold is too low for large groups, and it now grows with their size (`limit`). The same
20 worlds were run again with that version: every figure in the table above came out the same.

`python test_noisy.py` prints these figures and ends with 0 only if the outcomes are the recorded ones, the failure
included. `--sabotage`: 0 of 7 held.

**Added 2026-12-30: a replay by someone else.** ChatGPT (OpenAI) reports that its own run reproduced these outcomes: 6 of 7 held with the same failure at 32 shots, 0 of 7 with
`--sabotage`, and 512 of 522 for REAL-001. One coverage came out as 0.896 in place of 0.897, which changes no verdict. REAL-002 was not replayed. Label: CONTRIBUTOR REPORTED; its
logs were not seen here. Commits, versions, the reason for 0.896 (the NumPy version) and the six findings of the review: [REPRODUCED.md](REPRODUCED.md).

**Repairs asked for in that review.** (1) The workflow counted any failure of a `--sabotage` run as success, a crash included. `sabotage_gate.py` now asks for a verdict on every prediction and
no traceback, and is itself tested against 13 planted faults. (2) `noisy.py` accepted data that cannot be averages of ±1, as well as 0 or negative shots. It now refuses them.
