# SHIFT-001: processes that pull the state toward a fixed point

Status: RUN on 2026-12-30, 8 of 8 predictions held. Registered on the same day before any run on the worlds named here.
SELF-TESTED, simulated data only.

**Question.** `QSleuth` and, until now, `NoisySleuth` describe a process by a matrix that turns and shrinks the state.
Such a process leaves the fully mixed state alone (it is *unital*). A real qubit that loses energy is pulled toward its
ground state, so this does not hold for it. Nothing in this repository said so. How much does it matter, and does it
help to add the pull?

**What is new in `noisy.py`.** `NoisySleuth(..., shift=True)` adds one column to every map, the pull. The projection onto
completely positive maps includes it. `misfit(trajectories)` gives the squared error of every step in units of the
known shot noise. An average of 1 means that the processes found explain the data. The default stays `shift=False`, so the figures
of NOISE-001 and REAL-001 are those of the same search.

**Confirming run.** `python test_shift.py`, worlds 100 to 119, never used before. Two qubits, 260 trajectories of seven states to
fit, 200 fresh ones for the misfit.
- *loss*: five processes, each a random unitary followed by energy loss of 5 to 25 percent per step and qubit.
- *even*: five processes without a pull, as in NOISE-001.
- *memory*: **one** process, but the qubits interact with a third, hidden qubit that starts in any state and is kept
  (interaction strength 0.3 or 0.1 per step).

| No. | Prediction | Fails if |
|---|---|---|
| S1 | loss, with the pull: the right number at 128 and at 512 shots | fewer than 18 of 20 worlds at either |
| S2 | loss, without it, 512 shots: too many processes are found | right in more than 5 of 20, or fewer than five found in any |
| S3 | even, 128 shots: the extra column does no harm | right in fewer than 18 of 20, or the map error grows by more than a tenth |
| S4 | loss, 512 shots: the misfit tells the two apart in every world, at most 1.10 with the pull and at least 1.4 without | any world outside |
| S5 | the pull itself is found: mean error below 0.05 at 128 shots, below 0.025 at 512 | either is missed |
| S6 | every map is physical | any smallest Choi eigenvalue below -1e-9 |
| S7 | memory 0.3, 512 shots: the search invents several processes, and the misfit gives it away (above 1.10) | fewer than 18 of 20 |
| S8 | memory 0.1, 512 shots: the misfit does **not** see it (at most 1.10) | fewer than 18 of 20 |

S8 is a limit, not a success.

**Can the test fail?** `--sabotage` switches the pull off where it should be on and on where it should be off, leaves out the
projection, gives the even case worlds with loss, and swaps the two memory strengths. Every prediction has to fail.

**Seen before this registration (exploratory).** Worlds 1 to 4 of each kind at 128 and 512 shots. Loss without the pull: 5 to 6
found at 128 shots, 8 to 9 at 512, misfit 1.68 to 2.01 there. With it: five in all eight, misfit 1.02 to 1.05. Memory 0.3 at 512 shots: 3 to 4
found, misfit 1.16 to 1.23. Memory 0.1: one found, 1.02 to 1.05.

Provenance: direction by Chad Edward Holland; design, code and text by an AI system (Claude Duet, Anthropic).
Human review: not yet.

## Results (2026-12-30)

| No. | Outcome | Measured |
|---|---|---|
| S1 | held | 20 of 20 at 128 shots and 20 of 20 at 512 |
| S2 | held | right in 0 of 20, 8 to 10 processes found in place of 5 |
| S3 | held | 20 of 20; map error 0.104 with the extra column, 0.101 without |
| S4 | held | misfit 1.01 to 1.04 with the pull, 1.85 to 2.74 without |
| S5 | held | pull error 0.038 at 128 shots, 0.020 at 512 |
| S6 | held | smallest Choi eigenvalue above 0 in every world |
| S7 | held | 3 to 4 processes found where there is one, misfit 1.15 to 1.26 |
| S8 | held | one process found, misfit 1.02 to 1.07: the weak memory stays unseen |

`--sabotage`: 0 of 8 held, exit 1.

**On the ion data of REAL-001 (exploratory)** the pull changes little: 15, 21, 22, 12 and 20 groups in place of 15, 20, 22, 12 and 21, and 512 in place of 511
of the 522 sequences with their own kind (both with 12 starts). A test on data with energy loss is [REAL-003](REAL-003.md).
