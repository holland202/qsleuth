# SWITCH-001: processes that change on the way

Status: registered 2026-12-30, before any run on the worlds named here; run the same day, 7 of 7 held. SELF-TESTED, simulated data only.
The results stand at the end. The text up to there is as registered.

**Question.** QSLEUTH assumed that one process acts on a trajectory from beginning to end. If it changes on the way, every kind of change
looks like one more process. Can the search find the real processes, and where each change happened?

**What is new.** `switching.py`. It starts from the maps of `NoisySleuth(shift=True)`, gives every single step to a process by the cheapest
path (Viterbi, with a price on each change), fits the maps again, and drops a map as long as the data are explained nearly as well without
it. The price, 2 log(10 x number of steps), and the price of a map, p log(number of steps), follow from the known shot noise. They were set before
the first run and not changed.

**Known work.** Finding hidden switches in linear systems is an old subject (switched or jump Markov linear systems), and the best way to find
the moment of a change between two *known* channels has been studied (Nakahira, arXiv:2508.06785). One search of alphaXiv on 2026-12-30 found nobody who
sorts unknown quantum processes and their switching times from trajectories. That is no proof that nobody did.

**Confirming run.** `python test_switch.py`, worlds 100 to 119, never used before for this. Two qubits, two to six processes with energy loss (drawn), 300
trajectories of seven states.

| No. | Prediction | Fails if |
|---|---|---|
| W1 | 30 percent of the trajectories change once: the right number of processes at 512 and at 128 shots | fewer than 18 of 20 worlds at either |
| W2 | sorting whole trajectories instead gets it wrong, 512 shots | right in more than 8 of 20 |
| W3 | steps given to the right process: 99 percent at 512 shots, 97 at 128 | either is missed |
| W4 | changes found: 95 percent at 512 shots, 80 at 128, with at most 1 percent false alarms | any is missed |
| W5 | nothing changes: the right number in 18 of 20, at most 1 percent false alarms | either is missed |
| W6 | a chance of 20 percent to change at every step, 512 shots: the right number in 18 of 20, 99 percent of the steps right | either is missed |
| W7 | the misfit is at most 1.10 in all these worlds at 512 shots, and at least 1.5 for one process with a strong hidden memory (strength 1.0) | any world outside |

W7 matters because this search will also describe a memory as changes. Only the misfit says that this is wrong.

**Can the test fail?** `--sabotage` makes changes so expensive that none is ever found, makes them free where nothing changes, and replaces the memory by
ordinary worlds. W2 describes the old search, which the sabotage does not touch, so it still holds there; every other prediction has to fail.

**Seen before this registration (exploratory).** Worlds 1 to 3, four processes. 30 percent changing once: four found in all of them at 512, 128 and 64 shots, where whole
trajectories gave 8 to 11, 4 to 6 and 4. 80 percent changing, and hops with chances of 0.2 and 0.5, 512 shots: four in all. Steps right 0.996 to 1.000
at 512 shots, 0.971 to 0.997 at 128, 0.977 to 0.988 at 64. No false alarm. One process with a hidden memory: misfit 1.17 to 1.24 at strength 0.3, 2.8 to 3.7 at strength 1.0.

## Results (2026-12-30)

**What went wrong first.** The registration says that the sabotage run makes every prediction but W2 fail. It does not: W5 held there too.
Making changes free causes only 13 false alarms in 6000 trajectories at 512 shots, because the maps lie so far apart that the noise never makes
another one cheaper. So W5, as registered, shows little about the price. A check added afterwards (exploratory, worlds 1 to 6, four processes, nothing changes) shows what the
price is for:

| Shots | False alarms with the price | with free changes |
|---|---|---|
| 128 | 0 of 1800 | 211 of 1800 |
| 64 | 0 of 1800 | 510 of 1800 |
| 32 | 0 of 1800 (5 of 6 worlds right) | 1227 of 1800 (5 of 6 worlds right) |

**All seven predictions held.** "Changes found" counts trajectories that change and in which at least one change was found.

| Set (20 worlds each) | Right number | Whole trajectories sorted instead | Steps right | Changes found | False alarms | Misfit |
|---|---|---|---|---|---|---|
| 30 percent change once, 512 shots | 20 | 0 | 0.9999 | 1766 of 1771 | 0 of 4229 | 0.98 to 1.01 |
| 30 percent change once, 128 shots | 20 | 5 | 0.9953 | 1648 of 1779 | 0 of 4221 | 0.99 to 1.03 |
| nothing changes, 512 shots | 20 | 20 | 1.0000 | none to find | 0 of 6000 | 0.98 to 1.03 |
| 20 percent chance at every step, 512 shots | 20 | 0 | 0.9989 | 3965 of 3975 | 0 of 2025 | 0.98 to 1.01 |
| one process with a strong hidden memory | 0 | 0 | | | | 3.06 to 4.29 |

With the planted faults: 2 of 7 held (W2 and W5), exit code 1. W1 failed there only by one world (17 of 20 at 512 shots, 18 needed): even without looking for
changes, dropping superfluous maps often leaves the right number. What is lost then is where the changes are (0 found) and the fit (1.54 to 3.12).

**What this does not show.** The worlds are the ones the method was made for: sudden changes between a few fixed processes, known shot noise, no
misread outcomes. A slow drift is something else (REAL-002). No real data with known changes has been tried. One process with a memory is reported as several with
changes; only the misfit warns, and a weak memory (strength 0.1) goes unnoticed by it (SHIFT-001).

**Still open, not run.** Real data with a known switching process, for example a qubit next to a defect that jumps between two states.

Provenance: direction by Chad Edward Holland; design, code and text by an AI system (Claude Duet, Anthropic).
Human review: not yet.
