# REAL-002: does QSLEUTH notice that a process changes while it is being measured?

Status: RUN on 2026-12-30, 2 of 5 predictions held, **T2, T3 and T4 FAILED**. Real measurements, one trapped-ion qubit.
Registered on the same day before the data were searched.

**Data.** Two time-stamped runs, every shot with its time: Proctor et al., "Detecting and tracking drift in quantum
information processors", Nature Communications 11 (2020), doi:10.1038/s41467-020-19074-4; data doi:10.5281/zenodo.4033077, CC BY 4.0. Before this
registration only the description, the file list, the gate lists and the first two (shortest) circuits of each run had
been opened. The paper's general result was known: the first run drifts, the second was made after repairs.

**Method.** `real_ions_timed.py`. The search is the one of `real_ions.py` at this commit, not changed for these runs.
1. *Whole run*: one unit per gate sequence, all shots together, as in `real_ions.py`.
2. *Slices*: the shots of every circuit are cut into 4 equal parts in the order of time. One unit is one sequence in one
   part. All units go into one blind search that is not told which belong together. A sequence *moves* when its four
   parts do not all land in one group.
3. *Control*: the same with the shots of every circuit put in random order first, so that no part differs from another
   except by chance.

| No. | Prediction | Fails if |
|---|---|---|
| T1 | whole run: at least 95 percent of the sequences of both runs sit with their own kind or did what their group did | below 95 percent in either |
| T2 | first run: sequences move, at least 10 percent of them and at least 3 times as many as in the control | either is missed |
| T3 | second run: the share that moves, counted for sequences no longer than the longest of the first run, is less than half of the first run's | half or more |
| T4 | control: at most 5 percent move in either run | more |
| T5 | first run: the idle gate alone starts to move at fewer repeats than either of the two rotations alone | not fewer than both |

Provenance: direction by Chad Edward Holland; design, code and text by an AI system (Claude Duet, Anthropic).
Human review: not yet.

## Results (2026-12-30): the method as registered does not work

| No. | Outcome | Measured |
|---|---|---|
| T1 | held | run 1: 97 of 101 with their own kind and the other 4 did what their group did; run 2: 124 and 10 of 134 |
| T2 | **FAILED** | 36.6 percent of the sequences move in run 1, but 38.6 percent in the control |
| T3 | **FAILED** | run 2 up to the same length: 36.6 percent, the same as run 1 |
| T4 | **FAILED** | the control moves in 38.6 and 27.6 percent, not in 5 |
| T5 | held | 2 repeats against 8 and 8. With a control this bad it means nothing |

**Why.** Every part of the run had its own reading of the start states. The noise of that reading is shared by all
sequences of the part, so whole parts look shifted. The search had also reached its limit of 30 groups. With one common
reading and room for 60 groups the control still moved in 14 to 36 of about 100 to 134 sequences. Decay has no steps,
so the border between two groups falls at an arbitrary place, and noise carries slices across it. Counting group
changes is the wrong instrument for slow drift. `real_ions_timed.py` is kept as it ran and ends with 1.

## Follow-up: ask each sequence on its own (exploratory, the data had been seen)

`real_ions_changes.py` cuts the shots of a sequence into six parts and compares the states after it. The yardstick is
the same number with the shots in random order, 300 times over.

| | Run 1 (drifting) | Run 2 (after the repairs) |
|---|---|---|
| changed at p < 0.01 | 15 of 101 | 4 of 134 |
| expected by chance | 1.0 | 1.3 |
| from 1000 gates | 12 of 22 | 3 of 55 |
| strongest | the idle gate alone: 13, 59 and 98 noise units at 512, 1024 and 2048 repeats | 4 noise units |

With the shots in random order (`--sabotage`): 3 of 101 and 2 of 134, exit 1. This agrees with the published analysis,
which finds the drift with other means and in more detail. The follow-up still needs data that nobody here has seen.
