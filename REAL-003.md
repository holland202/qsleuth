# REAL-003: a superconducting qubit, with a measurement in the middle of the circuit

Status: RUN on 2026-12-30, 5 of 5 predictions held. Registered on the same day before any count of the data file had been
looked at. Real measurements, one transmon qubit.

**Data.** Rudinger et al., "Characterizing mid-circuit measurements on a superconducting qubit using gate set tomography",
arXiv:2103.03008, data doi:10.5281/zenodo.5146074, CC BY 4.0. At 39 waiting times (500 to 2020 ns after the measurement
pulse) four processes were run on six start states: an idle step, two quarter turns and a measurement in the middle of
the circuit. 1024 shots per circuit.

**Why this one.** The ion data of REAL-001 have next to no energy loss. Here the state is pulled: during the measurement
and the wait the qubit loses energy. [SHIFT-001](SHIFT-001.md) added such a pull to the search, on simulated data only.

**Method.** `real_transmon.py`. One unit is one process at one waiting time, 156 in all. The search sees the states before and
after, not the names. The result of the measurement is ignored (summed over), so it acts as one process.

| No. | Prediction | Fails if |
|---|---|---|
| V1 | from 1020 ns on, 104 units: at least 95 percent sit with their own kind, in 4 to 6 groups | either is missed |
| V2 | the measurement's pull along z is 0.02 to 0.07, that of every gate shorter than 0.015 | either is missed |
| V3 | without the pull the misfit of the measurement is at least 1.5 times as large, that of the gates at most 1.1 times | either is missed |
| V4 | up to 700 ns the measurement does not sit with the late ones | fewer than 5 of 6 outside |
| V5 | with the pull every kind has a misfit of at most 1.3 from 1020 ns on | any above |

**Known before this registration.** The paper had been read. It says that the qubit decays with a chance of about 4.2 percent during the
measurement and the wait of 2020 ns, reports for that waiting time a measurement whose z entry amounts to a pull of 0.036, and finds that data
before about 1000 ns do not fit one map per process, because the cavity still holds photons. V2 and V4 therefore ask whether a blind search
finds what the authors found with the names known. The list of circuits had been read, no counts. The evaluation was tried on invented data
(`--mock`), where all five hold.

**Can the test fail?** `--sabotage` gives every result to another start state.

Provenance: direction by Chad Edward Holland; design, code and text by an AI system (Claude Duet, Anthropic).
Human review: not yet.

## Results (2026-12-30)

| No. | Outcome | Measured |
|---|---|---|
| V1 | held | 104 of 104 units with their own kind, in 5 groups: idle, x turn and y turn 26 each, the measurement in two groups of 15 and 11 |
| V2 | held | pull of the larger measurement group +0.038 along z; idle 0.002, x turn 0.003, y turn 0.005 long |
| V3 | held | misfit of the measurement 0.93 with the pull, 1.93 without; idle 0.95 and 0.95, x turn 0.43 and 0.44, y turn 0.83 and 0.87 |
| V4 | held | 6 of 6 outside; in the search over all waiting times the measurement joins the late group from 1140 ns on |
| V5 | held | the largest is 0.95 |

`--sabotage`: 0 of 5, exit 1.

**The measurement fell into two groups.** They follow the waiting time: eight of the nine units from 1020 to 1340 ns are in
the smaller group, whose pull is 0.015, and all nine from 1700 ns are in the larger one. V2 quotes the larger group, as the script does.

**Looked at afterwards (exploratory).** A map fitted to the measurement at every waiting time on its own:

| Waiting time | Pull along z | Expected from the published T1 of 70.2 microseconds alone |
|---|---|---|
| 1020 to 1340 ns | 0.016 +- 0.005 | 0.031 |
| 1380 to 1700 ns | 0.030 +- 0.004 | 0.036 |
| 1740 to 2020 ns | 0.041 +- 0.002 | 0.040 |

At the longest waiting times the pull is what energy loss predicts. At shorter ones it is smaller. The paper explains errors at short waiting
times with photons left in the cavity; whether they also explain this was not tested.

The x turn has a misfit of 0.43, less than shot noise should leave. One reason is known: `GxGx` and `GxGxGx` are the same circuits in several places,
so states before and after share their counts there. The misfit of a quarter turn is therefore too low here, and V5 says little about it.

**What this does not say.** One qubit, one chip, four processes that differ strongly. With the names known, ordinary tomography does the same.
What is added is that the names were not needed. The paper's figure of 0.036 was known beforehand.
