# Pre-registration 2: replication on SWE-bench Multilingual with rules v2

Written before any held-out Multilingual trajectory was parsed. `extract.py` refuses to read them
unless `FROZEN2.lock` holds the sha256 of `rules2.py` + `rules.py` + `traj.py` (rules v2 import
parts of v1).

## Why

The first study (docs/PREREG.md) ran on SWE-bench Verified with rules v1. An independent review
found errors in those rules and showed that the pooled result was carried by weaker models. Both
findings came after the held-out data had been read, so neither could be tested there. This
replication uses data nobody in this project has looked at: other repositories, other languages.

## Data

Every `*_mini-v2.*` entry under `evaluation/multilingual` in `SWE-bench/experiments` at commit
`40f164d5b8f1d249bf95a6df8b74b577fd8e519d` (14 entries, 300 tasks). Entries that prove unusable
(no trajectories, duplicates by checksum, no verdicts) are excluded with the reason stated, before
the freeze. Split: `sha256(instance_id) mod 5 == 0` is development (62 tasks); the rest is held
out. The bucket does not allow listing this split's folder, so files are fetched by their
documented paths, built from each entry's per-task table (`data/MANIFEST_multilingual.tsv`, 8,187
files). A verdict-only audit found no duplicated entries; 13 of 14 per-task tables reproduce the
published score, and the fourteenth is within one point.

## Rules v2

`src/lastword/rules2.py`: rules v1 with the known errors fixed (a verification script taken for
an edit, suffix matching of file names, `bash -lc`, the `git stash` round trip, non-failure exit
codes, build directories counted as source) and with runners, test summaries and test paths for
Go, Rust, JavaScript/TypeScript, Java, Ruby, PHP and C/C++. Compiling without executing is not a
run. Rules v2 were tuned only on Multilingual development tasks and on the Verified development
split. Each red run is also labelled `tests`, `missing_dependency` or `other` at extraction time.

## What we expect, stated in advance

All 14 entries are models from the stronger part of the Verified leaderboard, run with scaffold
2.x. From the Verified results we expect:

- **R1 (tested).** How often a model submits not-green is a stable property of the model and
  harness: across models that appear on both leaderboards under scaffold 2.x, the not-green share
  on Multilingual (rules v2, held-out tasks) correlates positively with the share on Verified
  (rules v1, held-out tasks). Spearman correlation, one-sided permutation test. The 13 pairs,
  fixed here: Claude 4.5 Haiku, 4.5 Opus, 4.5 Sonnet, 4.6 Opus, DeepSeek 3.2, Gemini 3 Flash,
  Gemini 3 Pro, GLM 5, GPT 5.2 (high), GPT 5 mini, Kimi K2.5 and MiniMax 2.5, each against its
  scaffold 2.0.0 Verified entry, and Gemini 3.5 Flash against its 2.4.2 entry. GPT 5.2 Codex has
  no usable Verified entry. Reasoning effort differs inside some pairs.
- **R2 (estimated, expectation stated).** For these strong models the state at submission tells
  little about correctness: the Mantel-Haenszel odds ratio of resolved, green against not-green,
  strata = task, has a 95% interval that includes 1. We report the odds ratio and interval,
  resampling tasks and, separately, entries. If the interval lies above 1, the Verified finding
  "no sign of it for strong models" does not replicate, and we say so.
- **R3 (tested).** Among red runs, the kind matters: green patches resolve more often than
  patches submitted after an `other` red (odds ratio > 1, Cochran-Mantel-Haenszel, one-sided),
  while for a `tests` red the interval of the odds ratio includes 1 (estimated, not tested).

R1 and the tested half of R3 are Holm-corrected together at alpha 0.05.

Descriptive: per-entry shares of each state; the share of trajectories that hit a missing
dependency or command in any step; resolve rate by state.

## Validation

A stratified random sample of 30 held-out trajectories per state is labelled blind by two
readers from different model families (Claude Sonnet and the Codex CLI's default model), with a
prompt that names the runners of each language. Threshold: Cohen's kappa >= 0.7 on the state
against **each** reader. If either fails, R1 to R3 are reported as not confirmed. Agreement
between the two readers is reported as well. No human has labelled these trajectories; a human
pass remains open. On two development samples the state kappa against the Sonnet reader was 0.88
(after fixing the bugs it revealed) and 0.80 (fresh sample, no rule changed afterwards), lower
than on Verified, so failing the threshold is a real possibility.

Amendment, made before the freeze: the Codex reader's usage limit ran out on 2026-11-27 while it
was labelling the Verified sample. If it is still unavailable when the held-out data is read, the
state is checked against the Sonnet reader alone, R1 to R3 are reported as "pending the second
reader", and the second reading is added later with the rules unchanged.

## Limits fixed in advance

Observational. Fourteen entries, one harness generation, so entry-level tests have little power.
The Verified side of R1 uses rules v1 with their known errors. The red-kind label is a pattern on
the output. The same assistant wrote the rules and this document; the author has not reviewed
the choices below.

## Open decisions for the author

1. The three predictions and which of them are tested rather than estimated.
2. Strata = task only (14 entries of similar strength), not task x strength third.
3. Requiring agreement with both readers, at 0.7.
4. Running the replication under his blanket go-ahead before he reviewed pre-registration 1.
