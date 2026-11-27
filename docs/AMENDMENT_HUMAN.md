# Amendment to pre-registration 1: the blind human pass (reduced design)

Written on 2026-11-27, before any human label exists. `validation/human/answers.csv` is empty at
repository commit `230cc3b`. The scorer named below was written and saved together with this
document, before labelling started. The rule files and both lock files are unchanged.

## What the pre-registration says

`docs/PREREG.md`, "Validation of the rules": an independent reader labels a stratified random
sample of held-out trajectories (state at submission; whether the closing text claims
verification) without seeing the rule output. Planned readers: (1) an LLM reader, (2) the author,
blind. Threshold: Cohen's kappa >= 0.7 on the three-way state (unverified / red / green). If the
state fails the threshold, H1, H2 and H4 are reported as not confirmed.

## What changes, and why

1. **State only.** The human rater answers the three questions that define the state
   (`last_edit_step`, `ran_code_after_last_edit`, `last_run_failed`). The two closing-text
   questions are not collected. Reason: the closing-text claim label already failed the threshold
   against both LLM readers, so H3 is reported as not confirmed whatever a human would say.
   Consequence: the paper makes no claim of human validation for any text label.
2. **Thirty items.** The rater labels items 001 to 030 of `validation/human/`. The kit holds 60
   items: the first 60 of a seeded shuffle (seed 4242) of the 180-trajectory sample that the LLM
   readers labelled, so the first 30 are a random subset of that sample. The number was chosen by
   the author for effort, after seeing a simulation of how the precision of kappa depends on the
   number of items; the simulation used only the rules-against-LLM-reader table and no human label.
   Items 031 to 060 are not part of this test. If they are labelled later, they are reported
   separately as an extension and do not replace this result.
3. **One scoring, after all thirty.** Kappa is computed once, when all thirty items are answered.
   The scorer refuses to run on an incomplete sheet. No interim look.

## Estimator (same as for the LLM readers)

- Human state: `unverified` if `ran_code_after_last_edit` is false; otherwise `red` if
  `last_run_failed` is true, `green` if not (`validate.reader_state`).
- Rules state: rules v1, frozen (`data/derived/rows_test.jsonl`); a residual class counts as
  `other`, which is a disagreement with any human state.
- **Primary statistic:** Cohen's kappa on the three-way state, each item weighted by
  (population share of its sampling stratum) / (number of the thirty items in that stratum), the
  weighting used for the LLM readers. If a stratum has no item among the thirty, the primary
  statistic is the unweighted kappa, and that is stated.
- Interval: 95% percentile bootstrap over items, 5000 draws, seed 20261127.
- Also reported, not decisive: unweighted kappa, raw agreement, the full confusion table,
  agreement of the human with each LLM reader on the same items, agreement with rules v2, and the
  share of items where the human's `last_edit_step` equals the rules'.

## Decision rule

- Primary kappa >= 0.7: the paper may say that the state label agreed with one blind human rater
  (the author) on 30 trajectories, with the kappa and its interval.
- Primary kappa < 0.7: by the pre-registered rule H1, H2 and H4 are reported as not confirmed,
  whatever the LLM readers' agreement was.
- Either way the result, the confusion table and this amendment are published.

## Conditions on the rater

- Works alone. No language model or other person is asked about any of the thirty items.
- Does not open `KEY_do_not_open.json`, any rule output or reader output for these items, and does
  not run `lastword show` or the rules on them.
- May calibrate first on the nine training examples in `rotular.html`. Those are development-split
  trajectories outside the blind sample; the answer shown there is an LLM reader's, not a key.
- May revise answers until the sheet is exported for scoring. After scoring, answers are final.

## Limits stated in advance

One rater, who is the author, who knows the study's overall results (not any item's label), and
who applies the same written definition as the rules and the LLM readers: agreement shows that the
definition is applied consistently by a person, not that the definition is the right one. Thirty
items give a wide interval. The rater's calibration material shows an LLM reader's answers.
A second, external human rater remains open.

Scorer: `audit/score_state_only.py` (new file; it imports `validate.cohen`, `validate.reader_state` and
`stats.population` unchanged).

Correction made on the same day, before this file was committed and before any label existed: the
scorer was first placed in `validation/human/`, which is git-ignored and so could not be committed with
this amendment. It now lives in `audit/`. Only the way it locates the repository root changed; the
estimator, the threshold and the decision rule are as written above.
