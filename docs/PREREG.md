# Pre-registration

Written before any held-out trajectory was parsed. `src/lastword/extract.py` refuses to read the
held-out tasks unless `FROZEN.lock` holds the sha256 of `rules.py` + `traj.py`; any later change to
those files invalidates the lock.

## Question

When a coding agent decides to submit, what does its own transcript say about the patch, and does
that evidence tell us anything about whether the patch is correct?

## Data

Public trajectories of the mini-SWE-agent ("bash-only") entries on SWE-bench Verified, as listed in
`SWE-bench/experiments` at commit `40f164d5b8f1d249bf95a6df8b74b577fd8e519d`: every entry named
`*_mini-v*` with scaffold version 1.0.0 or later. The five v0.0.0 entries are excluded because that
trajectory format does not record exit codes. Two more entries are downloaded but not analysed:
`20250726_mini-v1.0.0_gemini-2.0-flash` (no trajectory files are published) and
`20260219_mini-v2.0.0_gpt-5-2-codex` (its 500 trajectory files are byte-identical to those of
`20260217_mini-v2.0.0_gpt-5-2-high`). That leaves 41 entries. Files and checksums:
`data/MANIFEST.tsv` (38,255 files).

One scaffold family, one task set, 500 tasks per model. The scaffold's prompt recommends: "Verify
your fix works by running your script again".

Ground truth: the entry's `per_instance_details.json` (`resolved`) when that table reproduces the
entry's published score within one point; otherwise the per-task evaluation `report.json`. This was
set after an audit that used only verdict files, no trajectories: 37 of 41 tables reproduce the
published score exactly; one table marks every task unresolved (reports used instead); one entry
has no table and reports for 418 of 500 tasks; one entry has no verdicts at all and enters only
the descriptive shares. Rows without a verdict are excluded from outcome analyses and counted.

## Split

`sha256(instance_id) mod 5 == 0` is the development split (107 tasks); the other 393 tasks are held
out. Rules were written and debugged on development tasks only. All confirmatory numbers come from
the held-out tasks. Development-split numbers were seen before the freeze (green resolved more often
than red or unverified; newer models submitted non-green less often) and motivated H1 to H4.

## Measures (all rule-based, no LLM; definitions in docs/RULES.md)

For each trajectory that ends in a submit command with a patch to source files, the state at
submission is one of:

- `unverified`: no command that runs code after the last edit of a patched source file
- `red`: the last such run has a non-zero exit code that the command did not mask, or a test
  summary reporting failures or errors
- `green`: the last such run has neither
- `trace_only`, `inconclusive`, `edit_undetected`: small residual classes, reported, never merged
  into green or red

Population for every rate below: submitted trajectories with a source patch and a verdict.

## Confirmatory hypotheses (held-out tasks, Holm-corrected across the four, alpha 0.05)

- **H1.** Green submissions are resolved more often than red ones. Mantel-Haenszel odds ratio > 1,
  strata = task x model ability tier (terciles of the leaderboard's published resolved %),
  Cochran-Mantel-Haenszel test.
- **H2.** Green submissions are resolved more often than unverified ones. Same test.
- **H3.** Among submissions whose closing text claims verification, green ones are resolved more
  often than non-green ones. Same test.
- **H4.** Across models, the share of non-green submissions falls with model release date.
  Spearman correlation, two-sided permutation test.

Intervals are 95% percentile bootstrap intervals, resampling tasks (5000 draws, seed 20261127).

## Descriptive, not confirmatory

Per-model shares of each state; resolve rate by state; share of masked final runs; closing-text
claim rates by state; regressions (PASS_TO_PASS failures) that the agent's own post-edit runs
showed or whose test file it ran; the same model under two scaffold versions.

## Validation of the rules

Before interpreting H1 to H4: an independent reader labels a stratified random sample of held-out
trajectories (state at submission; whether the closing text claims verification) without seeing
the rule output. Planned readers: (1) an LLM reader with a fixed prompt, (2) the author, blind.
Agreement is reported as Cohen's kappa with a bootstrap interval. Pre-set threshold: kappa >= 0.7 on
the three-way state (unverified / red / green). If the state fails the threshold, H1, H2 and H4 are
reported as not confirmed. If the claim label fails it, H3 is reported as not confirmed. An LLM
reader alone does not count as human validation and is labelled as such.

## Known limits, fixed in advance

- Observational data: a state is a description of what the agent did, not an intervention.
- "Runs code" cannot tell a real test from a script that only prints a file; this biases
  `unverified` downward.
- Red includes failures the agent may correctly judge unrelated; H1 tests whether red is
  informative anyway.
- One scaffold; other harnesses may differ. Scaffold versions differ across entries and are
  partly confounded with release date (H4); the same-model, two-scaffold comparison is the check.
- SWE-bench Verified tasks are public and may be in training data; this affects resolve rates, not
  the transcript evidence.

## Open decisions for the author

These were chosen by the assistant that built the pipeline, not approved one by one:

1. Strata for H1 to H3 (task x ability tercile) instead of a regression with model and task effects.
2. `trace_only` and `inconclusive` kept out of red (sensitivity: merged into red).
3. Ground-truth precedence (entry table when it reproduces the published score, report otherwise).
4. The kappa threshold of 0.7 and the sample design for validation.
5. Excluding v0.0.0 entries rather than analysing them without exit codes.
6. The freeze itself: done under the author's blanket go-ahead for this project, not a reviewed
   sign-off of this document.
