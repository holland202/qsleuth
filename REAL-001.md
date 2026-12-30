# REAL-001: QSLEUTH on real measurements, gate names hidden

Status: EXPLORATORY, 2026-12-30. SELF-TESTED. Not registered in advance. Guesses were noted before the code.

**Data.** Five runs with one trapped-ion qubit at Sandia, December 2014 to March 2015: Blume-Kohout et al., Nature
Communications 8, 14485 (2017), arXiv:1605.07674. `real_ions.py` fetches the files; they are not copied here. A sixth
run (April 2014) has too few complete sequences and was left out.

**Question.** Given only states before and after, how many different processes did the ion go through, and which
sequences did the same thing? The gate names are used only afterwards, to check.

## What came out

| Run | Sequences | Different ideal rotations | Groups found | With their own kind |
|---|---|---|---|---|
| 2014-12-02 | 47 | 8 | 15 | 44 |
| 2015-02-09 | 94 | 11 | 23 | 90 |
| 2015-03-02 | 116 | 11 | 22 | 113 |
| 2015-03-19 | 127 | 11 | 12 | 127 |
| 2015-03-30 | 138 | 11 | 21 | 138 |

- 512 of 522 sequences sit in a group of their own kind.
- **The other ten did what their group did, whatever their name says.** Example: in the run of 2014-12-02 the idle gate
  turned the ion. 32 idles turned it by 96 degrees, and the search put them with the single quarter turn. 64 idles
  turned it by 165 degrees, and the search put them with the half turn.
- In the newest run 11 groups lie within 0.3 of an ideal rotation and cover all 11. The other ten groups hold only
  sequences of 2048 to 8192 gates, which had drifted or decayed.

## What this does not show

- **It is not claimed as a new physical finding.** The authors report that the idle gate was the worst gate of the earlier
  runs and that these runs did not fit one fixed process per gate; they then improved it. Whether they also name this
  slow turning was not checked in their supplement. What is different here is that no gate names are needed.
- One qubit, and six known kinds of start states that all sequences of a run share. That is much easier than two qubits
  with unknown starts.
- "Within 0.3" and "did what their group did" (closer to the group than a third of the distance between the two ideal
  rotations) were chosen after looking at the data.
- "With their own kind" is easy to reach with many small groups. The number of groups has to be read beside it.

**Added 2026-12-30, after ChatGPT's review of pull request #1.** Two limits that this page did not state. (1) `real_ions.py` calls the search with `project=False`. The rebuilt maps of the ion runs are
therefore not forced to be physical, and were not checked for it. (2) "With their own kind" is the purity of groups that were named by their own majority, on the data they were built from. It is not
accuracy on held-out data, and the number of groups is not the number of processes: 15 groups stand for 8 ideal rotations in the first run.

`python real_ions.py --show` lists the ten sequences and the drifted groups. `--sabotage` mixes up which start state a
result belongs to: 277 of 522 with their own kind, no group near an ideal rotation, exit 1.

Provenance: direction by Chad Edward Holland; design, code and text by an AI system (Claude Duet, Anthropic).
Human review: not yet.
