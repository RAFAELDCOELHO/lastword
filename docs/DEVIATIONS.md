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
   often than its green ones; reading them showed missing-module errors, not failing tests. A
   second pass (`src/lastword/posthoc.py`) re-reads the last run of every red trajectory and sorts
   it by a pattern on the output: test summary with failures, missing module, other. The pattern
   was written while looking at held-out data and no reader has checked it. Green's odds ratio is
   0.90 [0.59, 1.36] against the first kind, 1.08 [0.62, 1.86] against the second,
   2.59 [1.80, 3.91] against the third.
5. **Small additions.** Also computed after the first held-out run and not pre-registered: the
   count of flat contradictions (6), the per-entry direction of the green effect
   (25 of 34 entries; exceptions: GPT 5 mini (2025-08-07) (medium), GPT 5 nano (2025-08-07) (medium), GPT 5.1 Codex (medium), Devstral Small (2512), Claude 4.5 Opus (high), Claude 4.6 Opus, GPT 5.2 (high), GPT 5 mini, Gemini 3.5 Flash), reader agreement by scaffold
   generation, agreement on the "admits a problem" label (kappa 0.59), and the
   not-green share by the reader's labels.

## Analyses added in answer to an independent review

A second model (Claude Opus, read-only access, not shown the author's conclusions) reviewed the
repository after the first results were written. It reproduced the headline numbers and found the
following, each then recomputed by `posthoc.py`:

- **The pooled effect is carried by weaker models.** Odds ratios by strength third (failed run /
  no run): weakest 1.99 [1.41, 2.91] / 3.80 [2.97, 4.93]; middle 1.52 [1.00, 2.34] / 1.22 [0.90, 1.64];
  strongest 0.83 [0.50, 1.36] / 0.82 [0.47, 1.37]. By scaffold generation: 1.x 2.43 [1.78, 3.39] /
  2.51 [2.03, 3.12]; 2.0.0 0.81 [0.45, 1.41] / 0.72 [0.42, 1.20].
- **Intervals.** One effect per entry and per task (logistic model, task bootstrap): 1.43 [1.07, 1.85] and
  1.60 [1.27, 1.99]. Mantel-Haenszel with entries resampled instead of tasks: [1.03, 2.46] and [1.33, 3.19].
  The Cochran-Mantel-Haenszel p-values assume independent trajectories and are optimistic. The
  strength thirds come from published scores, which include the held-out tasks' outcomes.
- **The scaffold 2.0.0 environment.** Some command hit a missing module in 94.3% of
  2.0.0 trajectories, against 26.4% under 1.x. The same-model comparison therefore
  mixes scaffold, environment and reasoning effort, and the meaning of both red and green in 2.0.0
  entries is weaker.
- **Regressions.** Two artefacts were removed from the reported rates: 302 of
  1,344 cases where every previously passing test failed, and sympy tasks, whose test ids
  the frozen rules cannot map to a file. Before: seen 4.8% [2.7, 7.1], file run
  22.0% [18.1, 25.7]. After: seen 6.0% [3.5, 8.6], file run 28.6% [24.1, 33.0].
- **The "admits a problem" label** was never validated and undercounts (8/60 by the
  rules against 16/60 by the reader in the failed-run stratum).

## Replication (docs/PREREG2.md)

Rules v2 were frozen in commit `ebbce74`, pushed to a remote before extraction. Outcome: R1 held
(0.77, Holm p = 0.0029); R2's stated expectation was wrong (2.24 [1.72, 2.95]); R3 failed
(0.62 [0.19, 1.36]). Not pre-registered, added after reading the result: the model with one effect per
entry and per task (2.56 [1.56, 4.19] for green against unverified), the estimate without the GPT 5.2
Codex entry (3.67 [2.57, 5.48]), and the per-entry raw comparison. The second reader was
unavailable (usage limit) when the held-out data was read, so the first report rested on one
reader (0.87 [0.72, 0.96]) and gave R1 as "held, pending the second reader", as the amendment written
before the freeze allows. The second reading ran later the same day, with rules, sample and prompt
unchanged: 0.93 [0.87, 0.98], above the threshold, so "pending" was dropped. The two readers agree with
each other on 73 of 90 trajectories (kappa 0.71, unweighted), which is
lower than their agreement with the rules. The regression analysis was not repeated: its test-id matching
is not adapted to other languages.

## Re-analysis of Verified with rules v2

Not a test: the Verified held-out tasks had been read. With the corrected rules the state changes
in 157 of 16,067 trajectories; not green 21.6% (v1:
21.9% [20.8, 23.0]); pooled odds ratios 1.52 [1.20, 1.95] and 2.14 [1.78, 2.58] (v1: 1.52 [1.19, 1.97], 2.06 [1.72, 2.48]);
strongest third 0.86 [0.51, 1.42] and 0.95 [0.54, 1.62] (v1: 0.83 [0.50, 1.36], 0.82 [0.47, 1.37]).
The known errors of the v1 rules did not drive any reported estimate.

## Second reader

Added after the review, not pre-registered: the Codex CLI's default model labelled the same
180-trajectory sample blind, with the same prompt. It finished 158 before the
account's usage limit ran out; the missing ones are the last of a shuffled sample. State kappa
against the rules 0.93 [0.89, 0.97]; between the two readers 0.92.

## Known errors of the frozen rules

Found by the review and by reading disagreements with the reader. The rules are left as frozen;
sizes are the reviewer's estimates from samples, not measurements.

| Error | Direction | Estimated size |
|---|---|---|
| A verification script that contains `.write(` and names a source file is taken for an edit; so is a redirect to a file whose name ends with a source file's name, and `rm`/`cp` of a file with the same base name. The run that follows is then not counted. | too many unverified | about 5% of unverified, 0.7 points of the share |
| `bash -lc "..."`: the quoted body is ignored, so an edit inside it is missed and the command counts as a run | too few unverified | a few trajectories, mostly one entry |
| A `git stash` ... `git stash pop` round trip counts as an edit | too many unverified | 32 trajectories |
| Non-zero exit codes that are not failures (pylint with messages, pytest exit 5) count as red | too many red | 26 of 987 reds |
| Build output and scratch directories are sometimes taken for source files | either | about 1.5% of rows |
| `python -m lastword.show` marks a failed `sed`/`git apply` as an edit, unlike `analyze` | display only | |

Net effect, judged by the blind reader's labels: the not-green share in the validation mix is
17.9% by the reader and 19.3% by the rules.

## Other notes

- The pre-registration names `data/MANIFEST.tsv`; the tracked copy is `MANIFEST.tsv` at the
  repository root and was added after the freeze.
- The freeze is a local git commit. Nothing outside this machine timestamps it.
- H4: entries are not independent (one model appears in up to three) and release date is
  confounded with model strength and harness version.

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
| H1 / H2 with one effect per entry and per task | 1.43 [1.07, 1.85] / 1.60 [1.27, 1.99] | 1.52 [1.19, 1.97] / 2.06 [1.72, 2.48] |
| H1 / H2 intervals, entries resampled | [1.03, 2.46] / [1.33, 3.19] | task bootstrap |
| Reader agreement, scaffold 1.x entries only | kappa 0.90 (n=117) (unweighted) | 0.91 (all, unweighted) |
| Reader agreement, scaffold 2.x entries only | kappa 0.93 (n=63) (unweighted) | |

## Rule changes before the freeze

All of these were made on the 107 development tasks, driven by disagreements with the blind reader
on two development samples (45 and 90 trajectories): a script written and run in the same command
was not counted as a run; `rm` of scratch files was counted as an edit; `git apply <file>` was not
counted as an edit; `conda run -n env python` and `./script.py` were not recognised as runs;
"No module named pytest" was counted as a failed run; `py_compile` was counted as a run. The
development-sample agreement is therefore optimistic and is not reported as validation.
