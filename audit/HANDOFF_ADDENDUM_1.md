# Handoff addendum 1: the blind human pass failed its threshold (28 November 2026)

Adds to `audit/HANDOFF_AUDIT.md`, section 6. Written after commit `9f0f4eb` ("Apply the independent audit"), which
still describes the human pass as not done. Full record: `audit/human_validation_result.md`. Raw answers:
`audit/human_answers_001_030.csv`.

## What happened

The author labelled kit items 001 to 030 (state questions only) under `docs/AMENDMENT_HUMAN.md`, committed and pushed
as `96a3dc7` before any label existed. The committed scorer was run once.

| Quantity | Value |
|---|---|
| Primary statistic: weighted Cohen's kappa on the three-way state, human against rules v1 | 0.247 [0.005, 0.554] |
| Threshold | 0.7 |
| Verdict | FAIL |
| Raw agreement | 16 of 30 |
| Unweighted kappa, human against rules v2 | 0.222 |
| Unweighted kappa, human against the first / second LLM reader | 0.167 (n = 30) / 0.306 (n = 26) |

## What must change in the repository

1. **Status of H1, H2 and H4: "not confirmed".** `docs/PREREG.md` says that if the state label fails the threshold, H1,
   H2 and H4 are reported as not confirmed; the amendment says this holds whatever the LLM readers' agreement was. Change
   the hypothesis tables, the abstract, the README summary and the results page accordingly. The test statistics stay
   reported, as for H3. Suggested status text: "not confirmed: the state label failed the pre-registered human validation
   (kappa 0.25 against one blind human rater on 30 trajectories; threshold 0.7)".
2. **Replace every "no human has validated any label" / "the human pass has not been done"** with what was done and how
   it came out: one rater (the author), blind, 30 trajectories, state only, 30 to 60 minutes, failed.
3. **Say what it does not show.** The human reading disagrees with the rules and with both LLM readers, which agree with
   one another (on the same 30 items the first LLM reader and the rules agree on 29). One rater at one to two minutes per
   transcript cannot settle which side is right. Do not write that the rules are wrong, and do not write that the LLM
   readers "validate" the rules in the human's place.
4. **The replication (R1 to R3).** `docs/PREREG2.md` made its verdicts depend on two LLM readers and left a human pass
   open, so their formal status does not change. Add to the limits that the only human check of the state label in this
   project (on Verified, rules v1; 0.222 against rules v2) failed.
5. **Numbers come from a file.** Reproduce the result file with the committed scorer and take the numbers from it:
   `python audit/score_state_only.py audit/human_answers_001_030.csv --out validation/test_kappa_human_state_only.json`.
   The primary kappa must print 0.24666602889866968 and the verdict FAIL; if it does not, stop and report. This is a
   reproduction of the single scoring, on the same answers; the answers file must not be edited.
6. **`docs/DEVIATIONS.md.tmpl`:** record (a) the result; (b) that the rater used `validation/human/rotular30.html`, a
   reduced view of the kit page; (c) the provenance note in `audit/human_validation_result.md` (the scorer's identity with
   the committed file was established the day after scoring, because the in-session checks could not read git);
   (d) the rater's declaration; (e) that an item-by-item review of the 14 disagreements by the author and the audit
   session is under way, is post hoc, and cannot change the verdict.
7. **README "Who did what":** the author has now done the human pass.

## What must not happen

- No relabelling, no exclusion of items, no change of threshold or estimator, no second scoring on altered answers.
- No use of the 14-item review, or of any later rater, to restore "supported". Later ratings are reported next to this
  result, labelled post hoc.

## Housekeeping

The files in `audit/` other than `score_state_only.py` are still untracked. Commit the folder as it is.
