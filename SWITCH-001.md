# SWITCH-001: processes that change on the way

Status: registered 2026-12-30, before any run on the worlds named here. SELF-TESTED, simulated data only.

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

Provenance: direction by Chad Edward Holland; design, code and text by an AI system (Claude Duet, Anthropic).
Human review: not yet.
