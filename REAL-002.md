# REAL-002: does QSLEUTH notice that a process changes while it is being measured?

Status: REGISTERED on 2026-12-30, before the data were searched. Real measurements, one trapped-ion qubit.

**Data.** Two time-stamped runs, every shot with its time: Proctor et al., "Detecting and tracking drift in quantum
information processors", Nature Communications 11, 5396 (2020), doi:10.5281/zenodo.4033077, CC BY 4.0. Before this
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
