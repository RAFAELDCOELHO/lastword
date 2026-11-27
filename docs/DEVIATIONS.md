# Deviations and sensitivity checks

Everything here happened after the held-out trajectories were first read. The rule files
(`rules.py`, `traj.py`) did not change after the freeze; `FROZEN.lock` still matches.

## Changes to the analysis code after the first held-out run

1. **Which rows the state shares use.** The first run computed shares only over submitted patches
   that have a verdict. The pre-registration says an entry without verdicts "enters only the
   descriptive shares", which requires counting patches without a verdict. Shares now use all
   submitted patches. Effect on H4: with verdict-only rows, Spearman -0.37 (n = 40
   entries, p = 0.021 before correction); as reported, -0.41 (n = 41). Both are
   negative and below 0.05. H1 to H3 use only rows with a verdict and did not change.
2. **Regressions.** The list of previously passing tests that a patch breaks exists only for
   entries that publish per-task evaluation reports. The first run divided by all failed patches
   (25.6% [22.2, 29.4]); the reported share divides by failed patches of entries with reports
   (33.5% [29.0, 38.3]). This analysis is descriptive, not one of the four hypotheses.
3. **Same model, two scaffolds.** The pre-registration lists this comparison as descriptive. The
   six pairs were chosen after the held-out data was read, by matching model identifiers.

4. **What kind of failure a red is.** Not pre-registered. One entry's red patches resolved more
   often than its green ones; reading them showed import errors, not failing tests. A second pass
   (`src/lastword/posthoc.py`) re-reads the last run of every red trajectory and sorts it by a
   pattern on the output: test summary with failures, import or missing-file error, other. The
   rule files are untouched. Result: green's odds ratio is 0.90 [0.59, 1.36] against reds of the
   first kind, 0.94 [0.58, 1.55] against the second, 3.54 [2.47, 5.29] against the third. H1
   as pre-registered pools the three (1.52 [1.19, 1.97]) and stands as written, but the pooled number
   should be read with this split. The split has not been checked by a blind reader.

## Outcome of the validation rule

The claim label ("the closing text claims verification") reached kappa 0.65 [0.46, 0.80] against the
blind reader, below the pre-set 0.7. By the pre-registered rule H3 is **not confirmed**, although
its test statistic is large (odds ratio 2.16 [1.52, 3.14], Holm p = 6.5e-06). Claim rates are reported as
unvalidated.

The blind reader was an LLM. The human pass named in the pre-registration has not been done.

## Sensitivity of the confirmatory results

| Check | Result | As reported |
|---|---|---|
| H1 with tracebacks and timeouts counted as red | odds ratio 1.47 [1.17, 1.86] | 1.52 [1.19, 1.97] |
| H1 with strata = task only (no ability tier) | 1.86 [1.48, 2.35] | 1.52 [1.19, 1.97] |
| H2 with strata = task only | 2.91 [2.44, 3.48] | 2.06 [1.72, 2.48] |
| Reader agreement, scaffold 1.x entries only | kappa 0.90 (n=117) (unweighted) | 0.91 (all, unweighted) |
| Reader agreement, scaffold 2.x entries only | kappa 0.93 (n=63) (unweighted) | |

## Rule changes before the freeze

All of these were made on the 107 development tasks, driven by disagreements with the blind reader
on two development samples (45 and 90 trajectories): a script written and run in the same command
was not counted as a run; `rm` of scratch files was counted as an edit; `git apply <file>` was not
counted as an edit; `conda run -n env python` and `./script.py` were not recognised as runs;
"No module named pytest" was counted as a failed run; `py_compile` was counted as a run. The
development-sample agreement is therefore optimistic and is not reported as validation.
