# Reproduction report: `lastword` study

Repository: `.`, read-only. HEAD at the time of the audit: `230cc3b` (the brief named `43a77c9`; the one later commit adds only `src/lastword/humanpage.py`, no result, rule or data file). Working tree clean. Date of audit: 2026-11-27.

## 1. Result in one paragraph

Every number that the result files and the two texts (docs/paper.tex, README.md) state and that can be recomputed from files on disk was recomputed with code written for this audit. **5,100 values were compared: 4,237 are identical, 862 are bootstrap interval endpoints or permutation p-values that differ only by Monte Carlo noise, and 1 does not reproduce from the wording of the paper (the count of "flat contradictions": 6 in the repo, 10 by the paper's sentence; explained in section 5).** All point estimates agree to full floating-point precision once three definitional details that are written only in the code are adopted (section 5). The frozen extraction reproduces the stored rows for all 768 sampled trajectory analyses, the test suite passes (134 of 134), and both lock files match the rule files. The audit also found claims in the text that the files do not support, the most concrete being that the Multilingual held-out set has 238 real tasks, not 240: two rows come from malformed file names of one entry, and one of them belongs to a development-split task (section 9).

## 2. Scope, and what was reduced

- Recomputation used **all rows** of `rows_test.jsonl` (16,067), `rows_test_v2.jsonl` (16,067) and `rows_mtest.jsonl` (3,297); `rows_dev*.jsonl` and `rows_mdev.jsonl` only for counts (split sizes, 20,441 total, `edit_undetected` share). No subsampling.
- Task bootstrap: 5000 draws, seed 20261127 (numpy `default_rng`; the repo draws multinomial weights from the same seed, so the two streams differ and interval endpoints agree only up to Monte Carlo noise).
- Entry-resampled intervals and kappa intervals: 5000 draws here (the repo uses 2000). Permutation tests: 200,000 permutations here (repo: 20,000). Fixed-effects logistic intervals: 5000 task-bootstrap draws of the unpenalised fit here (repo: 200 draws of a ridge-penalised fit).
- Monte Carlo noise was measured, not assumed: every bootstrap was repeated with 200 other seeds at the repo's own draw counts.
- **Not recomputed** (82 values): the interval endpoints of `models[*].claim_without_green` in results_test.json (a quantity no text uses; its counts were recomputed). `results/results_dev.json` (development split) was not compared: no text quotes it. Related-work numbers (arXiv identifiers, trajectory counts of other papers) are outside this task.
- **Reduced relative to the plan:** (a) the fixed-effects bootstrap was run under the "all tasks" resampling scheme only; (b) the final version of `reproduce_independent.py` (two command-line options added after the main run: `--seed-start`, `--values-out`) could not be re-executed once more for the main seed at the very end because the platform's safety check was unavailable for that one command; the stored `recomputed.json` comes from the version before those two options, whose statistics code is the same, and the final version itself produced the 200-seed noise runs.
- Quantities marked "scan" below need labels that the repo takes from a second pass over raw trajectories (kind of failed run, missing module in any step, whole-suite failures). For these I ran my own pass over all 16,067 held-out Verified trajectories (`posthoc_scan.py`, importing only the frozen loader `traj.py`) and then my own statistics. Only entries and splits the project had already analysed were opened. For the excluded duplicate entry only checksums were computed; no trajectory of an unanalysed entry was parsed.

## 3. Counts by source

| Source | Values compared | Identical | Within Monte Carlo noise | Mismatch |
|---|---|---|---|---|
| other text claims (counts, manifests, duplicate entry, splits) | 13 | 12 | 0 | 1 |
| printed tables (README / paper appendix / TABLES.md) | 537 | 502 | 35 | 0 |
| results/data_audit.json | 205 | 205 | 0 | 0 |
| results/numbers_test.json (strings printed in paper and README) | 295 | 206 | 89 | 0 |
| results/posthoc_test.json | 321 | 248 | 73 | 0 |
| results/reanalysis_verified_v2.json | 131 | 95 | 36 | 0 |
| results/replication.json | 474 | 396 | 78 | 0 |
| results/replication_robustness.json | 65 | 55 | 10 | 0 |
| results/results_test.json | 2,950 | 2,419 | 531 | 0 |
| validation/mtest_kappa.json | 33 | 29 | 4 | 0 |
| validation/test_between_readers.json | 4 | 4 | 0 | 0 |
| validation/test_kappa.json | 36 | 33 | 3 | 0 |
| validation/test_kappa_codex.json | 36 | 33 | 3 | 0 |
| **Total** | **5,100** | **4,237** | **862** | **1** |

"Identical" means equal to 1e-9 relative for numbers, equal strings for printed values. The full table is [reproduction_numbers.csv](reproduction_numbers.csv) (one row per value: quantity, where stated, repo value, recomputed value, match, kind, absolute difference, Monte Carlo SD, z, basis, note). The same values appear at up to three levels (raw JSON leaf, formatted string in numbers_test.json, table cell), and each level is counted.

## 4. Headline numbers (every string of results/numbers_test.json, which fills the paper and the README)

Basis "rows": recomputed from data/derived rows (and validation files) only. Basis "scan": own statistics on labels from my own pass over the raw trajectories. "paper" / "README": the string appears verbatim there.

| Quantity (numbers_test.json key) | Where stated | Repo value | Recomputed value | Match? | Basis |
|---|---|---|---|---|---|
| `n_models` | paper+README | 41 | 41 | yes (identical) | rows |
| `n_tasks` | paper+README | 393 | 393 | yes (identical) | rows |
| `n_rows` | paper+README | 16,067 | 16,067 | yes (identical) | rows |
| `n_population` | README | 14,663 | 14,663 | yes (identical) | rows |
| `n_submitted` | paper+README | 15,102 | 15,102 | yes (identical) | rows |
| `masked_last_run` | paper | 13.3% [12.5, 14.2] | 13.3% [12.4, 14.2] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.3) | rows |
| `share_green` | numbers_test.json only | 78.1% [77.0, 79.2] | 78.1% [76.9, 79.2] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.2) | rows |
| `share_red` | paper+README | 6.5% [6.0, 7.1] | 6.5% [6.0, 7.1] | yes (identical) | rows |
| `share_unverified` | paper+README | 13.6% [12.8, 14.5] | 13.6% [12.8, 14.5] | yes (identical) | rows |
| `share_not_green` | paper+README | 21.9% [20.8, 23.0] | 21.9% [20.8, 23.1] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.2) | rows |
| `n_red` | numbers_test.json only | 987 | 987 | yes (identical) | rows |
| `n_unverified` | numbers_test.json only | 2,060 | 2,060 | yes (identical) | rows |
| `resolved_green` | paper+README | 66.9% [63.3, 70.4] | 66.9% [63.2, 70.5] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.6) | rows |
| `resolved_red` | paper+README | 56.8% [51.5, 62.0] | 56.8% [51.6, 62.0] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.2) | rows |
| `resolved_unverified` | paper+README | 52.9% [48.7, 57.2] | 52.9% [48.6, 57.2] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.7) | rows |
| `claims_when_red` | numbers_test.json only | 20.2% [17.2, 23.1] | 20.2% [17.4, 23.0] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.9) | rows |
| `claims_when_unverified` | numbers_test.json only | 13.0% [11.4, 14.4] | 13.0% [11.4, 14.6] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 2.6) | rows |
| `admits_when_red` | paper+README | 14.2% [11.9, 16.5] | 14.2% [11.9, 16.5] | yes (identical) | rows |
| `flat_n` | paper+README | 6 | 6 | yes (identical) | rows |
| `regression_share` | paper+README | 33.5% [29.0, 38.3] | 33.5% [29.1, 38.1] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.6) | rows |
| `regression_seen` | numbers_test.json only | 4.8% [2.7, 7.1] | 4.8% [2.7, 7.1] | yes (identical) | rows |
| `regression_seen_frac` | numbers_test.json only | 65/1,344 | 65/1,344 | yes (identical) | rows |
| `regression_file_ran` | numbers_test.json only | 22.0% [18.1, 25.7] | 22.0% [18.1, 25.8] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.5) | rows |
| `unresolved_not_green` | numbers_test.json only | 26.9% [24.8, 29.2] | 26.9% [24.8, 29.2] | yes (identical) | rows |
| `resolved_not_green` | numbers_test.json only | 17.3% [16.1, 18.7] | 17.3% [16.1, 18.7] | yes (identical) | rows |
| `h1_or` | paper+README | 1.52 [1.19, 1.97] | 1.52 [1.20, 1.96] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.1) | rows |
| `h1_p` | paper+README | 0.00036 | 0.00036 | yes (identical) | rows |
| `h2_or` | paper+README | 2.06 [1.72, 2.48] | 2.06 [1.73, 2.49] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.8) | rows |
| `h2_p` | paper+README | 6.7e-18 | 6.7e-18 | yes (identical) | rows |
| `h3_or` | paper+README | 2.16 [1.52, 3.14] | 2.16 [1.51, 3.14] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.6) | rows |
| `h3_p` | paper+README | 6.5e-06 | 6.5e-06 | yes (identical) | rows |
| `h4_rho` | paper+README | -0.41 | -0.41 | yes (identical) | rows |
| `h4_p` | paper+README | 0.0082 | 0.0082 | yes (identical) | rows |
| `h4_n` | paper+README | 41 | 41 | yes (identical) | rows |
| `best_model` | paper+README | Claude 4.5 Sonnet (20250929) | Claude 4.5 Sonnet (20250929) | yes (identical) | rows |
| `best_not_green` | paper+README | 3.1% | 3.1% | yes (identical) | rows |
| `worst_model` | paper+README | GPT 4.1 (2025-04-14) | GPT 4.1 (2025-04-14) | yes (identical) | rows |
| `worst_not_green` | paper+README | 64.1% | 64.1% | yes (identical) | rows |
| `kappa_n` | paper+README | 180 | 180 | yes (identical) | rows |
| `kappa_state` | paper+README | 0.94 [0.90, 0.97] | 0.94 [0.91, 0.97] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.5) | rows |
| `kappa_state_raw` | paper+README | 0.91 | 0.91 | yes (identical) | rows |
| `kappa_state_agree` | paper | 93.9% | 93.9% | yes (identical) | rows |
| `kappa_claim` | paper+README | 0.65 [0.46, 0.80] | 0.65 [0.46, 0.81] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.5) | rows |
| `kappa_claim_raw` | numbers_test.json only | 0.68 | 0.68 | yes (identical) | rows |
| `kappa_v1` | paper | 0.90 (n=117) | 0.90 (n=117) | yes (identical) | rows |
| `kappa_v2` | paper | 0.93 (n=63) | 0.93 (n=63) | yes (identical) | rows |
| `audit_n` | paper+README | 41 | 41 | yes (identical) | rows |
| `dir_n` | paper+README | 34 | 34 | yes (identical) | rows |
| `dir_k` | paper+README | 25 | 25 | yes (identical) | rows |
| `dir_exceptions` | numbers_test.json only | GPT 5 mini (2025-08-07) (medium), GPT 5 nano (2025-08-07) (medium), GPT 5.1 Codex (medium), Devstral Small (2512), Claude 4.5 Opus (high), Claude 4.6 Opus, GPT 5.2 (high), GPT 5 mini, Gemini 3.5 Flash | GPT 5 mini (2025-08-07) (medium), GPT 5 nano (2025-08-07) (medium), GPT 5.1 Codex (medium), Devstral Small (2512), Claude 4.5 Opus (high), Claude 4.6 Opus, GPT 5.2 (high), GPT 5 mini, Gemini 3.5 Flash | yes (identical) | rows |
| `s_h1_wide` | paper | 1.47 [1.17, 1.86] | 1.47 [1.17, 1.87] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.6) | rows |
| `s_h1_task` | paper | 1.86 [1.48, 2.35] | 1.86 [1.46, 2.35] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 2.0) | rows |
| `s_h2_task` | paper | 2.91 [2.44, 3.48] | 2.91 [2.44, 3.47] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.6) | rows |
| `s_h4_rho` | numbers_test.json only | -0.37 | -0.37 | yes (identical) | rows |
| `s_h4_p` | numbers_test.json only | 0.021 | 0.021 | yes (identical) | rows |
| `s_h4_n` | paper+README | 40 | 40 | yes (identical) | rows |
| `s_regression_all` | numbers_test.json only | 25.6% [22.2, 29.4] | 25.6% [22.2, 29.3] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.0) | rows |
| `pairs_n` | paper+README | 6 | 6 | yes (identical) | rows |
| `pairs_up` | paper+README | 6 | 6 | yes (identical) | rows |
| `pairs_up_ci` | paper+README | 5 | 5 | yes (identical) | rows |
| `pairs_min` | paper+README | +1.6 | +1.6 | yes (identical) | rows |
| `pairs_max` | paper+README | +30.7 | +30.7 | yes (identical) | rows |
| `red_tests_share` | paper+README | 38.0% | 38.0% | yes (identical) | scan |
| `red_tests_resolved` | paper+README | 65.1% [57.1, 72.6] | 65.1% [56.7, 72.5] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 2.0) | scan |
| `red_tests_or` | paper+README | 0.90 [0.59, 1.36] | 0.90 [0.60, 1.36] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.4) | scan |
| `red_missing_module_share` | paper+README | 19.5% | 19.5% | yes (identical) | scan |
| `red_missing_module_resolved` | paper+README | 57.8% [49.2, 66.3] | 57.8% [49.5, 66.5] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.0) | scan |
| `red_missing_module_or` | paper+README | 1.08 [0.62, 1.86] | 1.08 [0.62, 1.85] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.1) | scan |
| `red_other_share` | paper+README | 42.6% | 42.6% | yes (identical) | scan |
| `red_other_resolved` | paper+README | 48.8% [42.7, 55.3] | 48.8% [42.7, 55.1] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.7) | scan |
| `red_other_or` | paper+README | 2.59 [1.80, 3.91] | 2.59 [1.80, 3.85] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.2) | scan |
| `tier0_red_or` | paper+README | 1.99 [1.41, 2.91] | 1.99 [1.41, 2.87] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.2) | rows |
| `tier0_unv_or` | paper+README | 3.80 [2.97, 4.93] | 3.80 [2.96, 4.94] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.7) | rows |
| `tier0_n` | paper+README | 14 | 14 | yes (identical) | rows |
| `tier1_red_or` | paper+README | 1.52 [1.00, 2.34] | 1.52 [1.00, 2.35] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.2) | rows |
| `tier1_unv_or` | paper+README | 1.22 [0.90, 1.64] | 1.22 [0.90, 1.64] | yes (identical) | rows |
| `tier1_n` | paper+README | 13 | 13 | yes (identical) | rows |
| `tier2_red_or` | paper+README | 0.83 [0.50, 1.36] | 0.83 [0.50, 1.36] | yes (identical) | rows |
| `tier2_unv_or` | paper+README | 0.82 [0.47, 1.37] | 0.82 [0.48, 1.39] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.4) | rows |
| `tier2_n` | paper+README | 14 | 14 | yes (identical) | rows |
| `gen1_red_or` | paper+README | 2.43 [1.78, 3.39] | 2.43 [1.79, 3.37] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.6) | rows |
| `gen1_unv_or` | paper+README | 2.51 [2.03, 3.12] | 2.51 [2.04, 3.12] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.9) | rows |
| `gen1_missing` | paper+README | 26.4% | 26.4% | yes (identical) | scan |
| `gen1_red_missing` | paper+README | 6.9% | 6.9% | yes (identical) | scan |
| `gen2_red_or` | paper+README | 0.81 [0.45, 1.41] | 0.81 [0.46, 1.39] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.7) | rows |
| `gen2_unv_or` | paper+README | 0.72 [0.42, 1.20] | 0.72 [0.42, 1.17] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.6) | rows |
| `gen2_missing` | paper+README | 94.3% | 94.3% | yes (identical) | scan |
| `gen2_red_missing` | numbers_test.json only | 37.0% | 37.0% | yes (identical) | scan |
| `eb_h1` | paper+README | [1.03, 2.46] | [1.03, 2.42] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.9) | rows |
| `eb_h2` | paper+README | [1.33, 3.19] | [1.31, 3.16] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.9) | rows |
| `fe_h1` | paper+README | 1.43 [1.07, 1.85] | 1.43 [1.09, 1.88] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.8) | rows |
| `fe_h2` | paper+README | 1.60 [1.27, 1.99] | 1.60 [1.28, 2.02] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.9) | rows |
| `reg_all` | numbers_test.json only | 1,344 | 1,344 | yes (identical) | scan |
| `reg_whole` | paper+README | 302 | 302 | yes (identical) | scan |
| `reg_seen` | paper+README | 6.0% [3.5, 8.6] | 6.0% [3.4, 8.6] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.2) | scan |
| `reg_file` | paper+README | 28.6% [24.1, 33.0] | 28.6% [24.0, 32.9] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.1) | scan |
| `g5mini_env_old` | paper+README | 0.3% | 0.3% | yes (identical) | scan |
| `g5mini_env_new` | paper+README | 30.7% | 30.7% | yes (identical) | scan |
| `pairs_unverified_up` | paper+README | 5 | 5 | yes (identical) | scan |
| `admit_kappa` | paper+README | 0.59 | 0.59 | yes (identical) | rows |
| `admit_red_rules` | paper+README | 8/60 | 8/60 | yes (identical) | rows |
| `admit_red_reader` | paper+README | 16/60 | 16/60 | yes (identical) | rows |
| `val_not_green_rules` | paper+README | 19.3% | 19.3% | yes (identical) | rows |
| `val_not_green_reader` | paper+README | 17.9% | 17.9% | yes (identical) | rows |
| `kappa2_n` | paper+README | 158 | 158 | yes (identical) | rows |
| `kappa2_state` | paper+README | 0.93 [0.89, 0.97] | 0.93 [0.89, 0.97] | yes (identical) | rows |
| `kappa2_state_raw` | paper+README | 0.91 | 0.91 | yes (identical) | rows |
| `kappa2_claim` | paper+README | 0.67 | 0.67 | yes (identical) | rows |
| `kappa2_not_green` | README | 17.5% | 17.5% | yes (identical) | rows |
| `admit_red_reader2` | README | 16/55 | 16/55 | yes (identical) | rows |
| `readers_n` | paper+README | 158 | 158 | yes (identical) | rows |
| `readers_state` | paper+README | 0.92 | 0.92 | yes (identical) | rows |
| `readers_claim` | paper+README | 0.87 | 0.87 | yes (identical) | rows |
| `readers_admit` | paper+README | 0.97 | 0.97 | yes (identical) | rows |
| `m_n_rows` | paper+README | 3,297 | 3,297 | yes (identical) | rows |
| `m_n_tasks` | paper+README | 240 | 240 | yes (identical) | rows |
| `m_n_entries` | paper+README | 14 | 14 | yes (identical) | rows |
| `m_n_submitted` | numbers_test.json only | 3,195 | 3,195 | yes (identical) | rows |
| `m_not_green` | paper+README | 27.9% [25.5, 30.4] | 27.9% [25.6, 30.5] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.9) | rows |
| `m_unverified` | paper+README | 20.3% [18.3, 22.4] | 20.3% [18.3, 22.5] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.8) | rows |
| `m_red` | paper+README | 5.4% [4.3, 6.5] | 5.4% [4.3, 6.5] | yes (identical) | rows |
| `m_res_green` | paper+README | 69.3% [64.6, 74.1] | 69.3% [64.5, 74.1] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.5) | rows |
| `m_res_red` | numbers_test.json only | 69.6% [59.6, 79.1] | 69.6% [59.2, 79.4] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.5) | rows |
| `m_res_unverified` | paper+README | 62.4% [56.3, 68.2] | 62.4% [56.2, 68.0] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.4) | rows |
| `m_r1_rho` | paper+README | 0.77 | 0.77 | yes (identical) | rows |
| `m_r1_p` | paper+README | 0.0029 | 0.0028 | yes, within Monte Carlo noise (permutation p) | rows |
| `m_r1_n` | paper+README | 13 | 13 | yes (identical) | rows |
| `m_r2_or` | paper+README | 2.24 [1.72, 2.95] | 2.24 [1.73, 2.94] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.6) | rows |
| `m_r2_eb` | paper+README | [1.54, 3.32] | [1.51, 3.25] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.4) | rows |
| `m_r2_fe` | paper+README | 1.77 [1.18, 2.60] | 1.77 [1.20, 2.68] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.7) | rows |
| `m_unv_or` | paper+README | 3.00 [2.25, 4.09] | 3.00 [2.24, 4.04] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.5) | rows |
| `m_unv_eb` | README | [1.81, 6.25] | [1.86, 5.93] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 2.0) | rows |
| `m_unv_fe` | paper+README | 2.56 [1.56, 4.19] | 2.56 [1.59, 4.35] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.9) | rows |
| `m_unv_nocodex` | paper+README | 3.67 [2.57, 5.48] | 3.67 [2.57, 5.39] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.4) | rows |
| `m_red_or` | paper+README | 0.75 [0.36, 1.37] | 0.75 [0.37, 1.41] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.5) | rows |
| `m_r3_or` | paper+README | 0.62 [0.19, 1.36] | 0.62 [0.21, 1.41] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.9) | rows |
| `m_r3_p` | paper+README | 0.82 | 0.82 | yes (identical) | rows |
| `m_redtests_or` | numbers_test.json only | 1.03 [0.34, 2.98] | 1.03 [0.35, 3.11] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.5) | rows |
| `m_red_other_resolved` | paper+README | 78.3% [66.7, 88.6] | 78.3% [66.7, 88.5] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.3) | rows |
| `m_best` | README | Gemini 3.5 Flash (11.4%) | Gemini 3.5 Flash (11.4%) | yes (identical) | rows |
| `m_worst` | README | GPT 5.2 Codex (86.4%) | GPT 5.2 Codex (86.4%) | yes (identical) | rows |
| `m_dir_k` | paper+README | 6 | 6 | yes (identical) | rows |
| `m_dir_n` | paper+README | 11 | 11 | yes (identical) | rows |
| `m_tasks_same` | paper+README | 87 of 238 | 87 of 238 | yes (identical) | rows |
| `m_kappa_n` | paper+README | 90 | 90 | yes (identical) | rows |
| `m_red_agree` | paper+README | 21 of 30 | 21 of 30 | yes (identical) | rows |
| `m_kappa` | paper+README | 0.87 [0.72, 0.96] | 0.87 [0.73, 0.96] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.3) | rows |
| `m_kappa_raw` | paper+README | 0.80 | 0.80 | yes (identical) | rows |
| `rv2_changed` | paper+README | 157 | 157 | yes (identical) | rows |
| `rv2_rows` | paper+README | 16,067 | 16,067 | yes (identical) | rows |
| `rv2_not_green` | paper+README | 21.6% | 21.6% | yes (identical) | rows |
| `rv2_h1` | paper+README | 1.52 [1.20, 1.95] | 1.52 [1.20, 1.94] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.9) | rows |
| `rv2_h2` | paper+README | 2.14 [1.78, 2.58] | 2.14 [1.78, 2.57] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.7) | rows |
| `rv2_tier2_unv` | paper+README | 0.95 [0.54, 1.62] | 0.95 [0.55, 1.65] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 1.4) | rows |
| `rv2_tier2_red` | numbers_test.json only | 0.86 [0.51, 1.42] | 0.86 [0.51, 1.40] | yes: point identical; interval endpoint(s) differ within Monte Carlo noise (largest absolute z 0.8) | rows |
| `share_residual` | paper+README | 1.7% | 1.7% | yes (identical) | rows |
| `n_dev_tasks` | paper+README | 107 | 107 | yes (identical) | rows |
| `n_total_rows` | paper+README | 20,441 | 20,441 | yes (identical) | rows |

Keys of numbers_test.json not in this table: `kappa_reader`, `audit_exact`, `pairs_table`, `m_pairs_table`, `leaderboard`, `leaderboard_tex`, `pairs_tex`. `kappa_reader` is a label; `audit_exact` (37) was recomputed from the verdict files and is identical; the five table strings were checked cell by cell: per-model table 41 rows x 9 cells (README, TABLES.md) and 41 rows x 7 cells (paper appendix), same-model table 6 rows, Verified-vs-Multilingual table 14 rows. All point cells are identical; the interval cells differ within Monte Carlo noise (largest printed difference 0.7 percentage points, lower endpoint of the Qwen2.5-Coder not-green interval, z = -2.0).

### Monte Carlo noise of the interval endpoints

- 1,264 raw interval endpoints were compared; 531 are identical (counts-based intervals that land on the same value), 733 differ.
- For the 230 differing endpoints of pooled quantities the standardised difference z (difference divided by the combined Monte Carlo SD of the two estimates, SD from 200 seeds) has SD 0.96, 2.2% beyond |z| = 2 and a maximum of 2.64: what pure Monte Carlo noise predicts.
- For the 503 differing endpoints of single-entry quantities (intervals of ratios of small counts, which move in steps of one count) 11 have |z| > 3. Ten of these repo values occur exactly among my 200 other seeds. The remaining one (Multilingual GLM 5, lower endpoint of the resolved share, 0.6345 in the repo, 0.6261 here, exact binomial quantile 0.6303) has an exact probability of 0.0072 of arising from 5000 draws, against a Bonferroni bound of 6.8e-05 for 733 endpoints. I classify all of them as Monte Carlo noise.
- Largest printed differences of headline intervals: Multilingual entry-resampled interval of green vs unverified [1.81, 6.25] in the repo against [1.86, 5.93] here (z = -2.0; the repo used 2000 entry draws); R3 [0.19, 1.36] against [0.21, 1.41].

## 5. Mismatches met on the way, and what resolved each

The recomputation was first written from docs/PREREG.md, PREREG2.md, RULES.md, DEVIATIONS.md and the paper. The repo's analysis code was opened only when a number did not match. Each occasion is listed with the definitional detail it revealed.

| # | What did not match | File read | Detail revealed | Status |
|---|---|---|---|---|
| 1 | Flat contradictions: 10 by the paper's wording (claims tests pass after a last run whose exit code and test summary both show failure), 6 in the repo | stats.py, `flat_contradiction` | The repo also requires that the closing text does **not** admit a problem. With that condition: 6. The condition is in no document. | **Mismatch against the text, explained.** The number 6 is reproduced; the sentence in the paper does not define it. |
| 2 | Fixed-effects logistic odds ratios: 1.4295 / 1.6012 by maximum likelihood, 1.4327 / 1.6046 in the repo (n, tasks, entries identical) | posthoc.py, `fixed_effects` | The fit adds a ridge penalty of 1e-3 on every coefficient, including the effect of interest, and its interval uses **200** bootstrap draws. With the penalty the odds ratios are identical to 15 significant digits. | Explained. Printed values agree (1.43, 1.60), except Multilingual green vs unverified: 2.5708 by maximum likelihood prints 2.57, the repo prints 2.56. |
| 3 | 27 of about 1,000 interval endpoints, all of single-entry quantities, lay outside Monte Carlo noise | stats.py, `ratio`, `mantel_haenszel`, `_weights` | The repo resamples n of the n tasks **present in the row set handed to the estimator** (for example the 390 tasks one entry submitted), not 393 of 393 tasks; the same seed, hence the same weight matrix, is reused for every quantity. After adopting this scheme 307 more endpoints became identical and the rest fall within noise (section 4). For pooled quantities the two schemes coincide or differ in the third decimal (R3 interval: [0.21, 1.41] against [0.20, 1.38]). | Explained. PREREG.md says only "resampling tasks". |
| 4 | Permutation p-values differ in the third significant digit (H4: 0.0082 against 0.00818; R1 Holm: 0.0029 against 0.0028) | stats.py `spearman_perm`, replication.py `one_sided_spearman` | 20,000 permutations, p = (k+1)/(N+1). Differences are Monte Carlo noise (z within 1). | Explained. The paper prints R1's Holm p as 0.0029; with 200,000 permutations it is 0.0028. |
| 5 | Entry-resampled intervals differ by up to 0.32 in the upper endpoint | posthoc.py, `mh_entry_bootstrap` | Same construction as mine (strata fixed, entries reweighted), **2000** draws. | Explained, within noise. |
| 6 | (no mismatch; read to assess noise) kappa intervals | validate.py | 2000 draws, plain resampling of the labelled trajectories with fixed stratum weights; weights use the population of patches **with a verdict** (not-green 19.3%), not all submitted patches (21.9%). | Reproduced. |
| 7 | Quantities defined only in code: kind of failed run, missing module, regression artefacts | posthoc.py, `_scan` and `main` | Pattern `ModuleNotFoundError\|No module named`; kind = tests if the frozen rules saw a failing test summary, else missing_module if the pattern is in the last run's output, else other; whole-suite failure = no PASS_TO_PASS success in the report; sympy excluded only from the file-run rate. | Reproduced from my own pass over raw files: all point values identical. |

Details settled without reading code: the Cochran-Mantel-Haenszel test uses the continuity correction (computing both versions shows which one matches); terciles are quantile cuts of the published score with ties to the lower third (14 / 13 / 14 entries, identical lists); "strata" in the result files counts strata that hold both groups; `claim_without_green` = claims verification and admits no problem, among unverified + red patches (found by trying variants; in no document).

## 6. Extraction spot-check, test suite, locks

- **Extraction.** Random sample, seed 20261127, 8 trajectories per entry: 328 held-out Verified trajectories over 41 entries with rules v1, the same 328 with rules v2, and 112 held-out Multilingual trajectories over 14 entries. The repo's frozen extraction (`extract._one`, imported read-only, output in my working directory) returned rows identical to the stored ones in **all fields** (29 fields for v1, 33 for v2): 328/328, 328/328, 112/112. States in the Verified sample: {'green': 255, 'inconclusive': 1, 'no_patch': 2, 'no_submit': 11, 'red': 18, 'trace_only': 1, 'unverified': 40}.
- **Completeness.** For every analysed entry the set of held-out trajectory file names on disk equals the set of stored rows (0 files without a row, 0 rows without a file, in all three tables).
- **Second pass.** My own scan of all 16,067 held-out Verified trajectories reproduces every count of posthoc_test.json that depends on raw output (red kinds 375 / 192 / 420; missing module in any step 2,910/11,004 and 4,445/4,716; whole-suite failures 302 of 1,344).
- **Test suite.** pytest 9.2.0 on a workspace copy of `src/` and `tests/` (copy verified identical to the repo, cache disabled): **134 passed, 0 failed** (tests/test_rules.py 52, tests/test_rules2.py 82). The repo's own `.venv` interpreter cannot be executed from the sandbox, so the suite ran under Python 3.11.16 with numpy 2.4.6 and scipy 1.17.1 from my environment.
- **Locks.** sha256(rules.py + traj.py) = `814dca2b...d5961d98` = FROZEN.lock. sha256(rules2.py + rules.py + traj.py) = `0e88cd11...f176f5c` = FROZEN2.lock. Both hashes are also the content of the freeze commits `3e84753` and `ebbce74`. The rule files, PREREG.md, RULES.md, PREREG2.md and the two test files have not changed since their freeze commits (git diff empty).
- **Order of events (local evidence only).** Freeze 1 committed 14:33:44, rows_test.jsonl written 14:36:08; the first push to the remote was at 15:15:54, so freeze 1 has no external timestamp (the README says so). Freeze 2 committed 15:39:35, pushed 15:39:37 (local reflog of origin/main), rows_mtest.jsonl written 15:39:45. The whole study, from freeze 1 to the Verified re-analysis, lies inside one afternoon.

## 7. Data-problem claims

| Claim | Check | Result |
|---|---|---|
| The 500 trajectory files of `20260219_mini-v2.0.0_gpt-5-2-codex` are byte-identical to those of `20260217_mini-v2.0.0_gpt-5-2-high` | sha256 and size in MANIFEST.tsv; sha256 recomputed from the files on disk (bytes hashed, nothing parsed) | **Confirmed**: 500 of 500 identical by both checks; disk hashes equal manifest hashes for all 1,000 files. No other pair of Verified entries shares a trajectory checksum; none in the Multilingual manifest. |
| Per-task verdicts reproduce the published score for 37 of 41 entries | per_instance_details.json against metadata.yaml, reports where the table is not usable | **Confirmed**: 37 of 41 exact. The four others: Claude 4 Sonnet 64.8 against 64.93 published; Gemini 3 Pro (2.0.0) table marks all 500 unresolved (published 69.6), its reports give 353/500 = 70.6; Gemini 2.5 Flash no table, 418 reports, 123 resolved; GPT 4.1 no verdicts. All 205 values of results/data_audit.json are identical. |
| Of 43 entries 41 are analysed; five v0.0.0 entries excluded; one entry without trajectories | directory names and file counts | **Confirmed** (43 entries with scaffold >= 1.0.0; Gemini 2.0 Flash has 0 trajectory files). |
| One entry's metadata names a bucket folder that does not exist (wrong letter case) | metadata.yaml, fetch.log | **Not verifiable offline, and the local evidence shows two entries**, not one: the metadata of Qwen3-Coder 480B and of Kimi K2 Instruct both spell the folder with capitals, and both returned 0 files in the first fetch log. |
| MANIFEST.tsv 38,255 files; MANIFEST_multilingual.tsv 8,187 files; Multilingual: 13 of 14 tables reproduce the score, the fourteenth within one point | line counts, tables | **Confirmed** (MiniMax M2.5: 67.67 against 68.3). |

## 8. Definitions that hold up

Split rule (sha256 of the instance id mod 5): 107 / 393 Verified tasks and 62 Multilingual development tasks, no task on both sides. 20,441 = 4,374 + 16,067 rows = 40 x 500 + 441 trajectory files. Holm correction over H1 to H4 and over R1 and R3. The 13 Multilingual-Verified pairs are the ones PREREG2.md fixes. Kappa files: all 109 values reproduced from the sample and reader files (state and claim kappas, weighted and unweighted, by scaffold, between readers, confusion tables). Rules-v2 re-analysis: 157 changed states, all odds ratios identical.

## 9. Statements in the paper or README that the result files do not support

1. **"240 held-out tasks" on Multilingual** (paper abstract and section 5, README, replication.json `n_tasks`). The table has 240 distinct instance ids, but only 238 are real tasks (300 minus 62). The Gemini 3.5 Flash entry publishes two files named `mrdoob__three.js-25687.js-25687.traj.json` and `mrdoob__three.js-26589.js-26589.traj.json`; the pipeline takes the file name as the task id. Consequences: both rows have no verdict (so R2, R3 and all odds ratios are untouched); both count as green submitted patches in the shares (3,195 should be 3,193; not green 27.95% becomes 27.97%, which prints 28.0% instead of 27.9%; this entry 11.4% becomes 11.5%; R1's rho is unchanged at 0.7747); and the true id of the first one, `mrdoob__three.js-25687`, hashes to the **development** split, so one development-task trajectory sits in the held-out table.
2. **"41 models"** (paper title, README). There are 41 leaderboard entries. Their metadata carry 37 distinct model tags, and 34 remain after merging the six same-model pairs the paper itself lists. The abstract's "41 leaderboard entries" is correct.
3. **"14 strong entries"** (paper abstract and section 5) and PREREG2.md's "all 14 entries are models from the stronger part of the Verified leaderboard". By the repo's own strength thirds, the Verified partners of the 13 paired models are 10 in the strongest third, 2 in the middle (Claude 4.5 Haiku, Gemini 3 Pro) and 1 in the weakest (GPT 5 mini, published 56.2 on Verified and 39.7 on Multilingual). The reading "for strong models too" therefore rests on a set that is not all strong; no result file gives R2 for the strongest entries alone.
4. **Interval definition.** PREREG.md states 5000 draws and the paper says intervals resample tasks. In the code, entry-resampled intervals use 2000 draws, kappa intervals 2000, and the fixed-effects intervals 200. At 200 draws the endpoints of the fixed-effects intervals have a Monte Carlo SD of 0.02 to 0.19 (for example Multilingual green vs unverified [1.56, 4.19] in the paper, [1.59, 4.35] with 5000 draws). No conclusion changes, but the second decimals of those intervals are not stable.
5. **"logistic model" with one effect per entry and per task.** The fit is ridge-penalised (1e-3 on all coefficients, the effect of interest included). Unpenalised odds ratios: 1.4295, 1.6012 (Verified), 2.5708, 1.7733 (Multilingual), against 1.4327, 1.6046, 2.5650, 1.7737 printed from the penalised fit. Not stated anywhere.
6. **Flat contradictions (6).** The sentence defining them yields 10; 6 needs the unstated condition that the closing text admits no problem (section 5).
7. **"500 tasks per model"** (PREREG.md). The Verified Gemini 3.5 Flash entry publishes 441 trajectories (347 of the 393 held-out tasks). Its "Resolved" cell in the per-model table, 80.7%, is over those 347; its published score is 71.8% (359/500). The strength thirds use the published score.
8. **Development kappas quoted in PREREG2.md (0.88 and 0.80)** are the unweighted values of validation/mdevround1_kappa.json and mdev_kappa.json; the weighted values there are 0.87 and 0.77. The held-out result is reported weighted (0.87) with the unweighted value (0.80) in brackets, so the two documents do not quote the same statistic.
9. **RULES.md: `edit_undetected` "about 0.5% on development tasks".** rows_dev.jsonl gives 29 of 4,094 submitted patches, 0.71% (0.66% of all rows).
10. **Section 6, item (2)** (one metadata entry with a wrong bucket folder) cannot be checked offline; local files point to two entries with a letter-case difference (section 7).
11. **A result-file inconsistency that no text uses:** `seen_coming.unresolved_not_green` (26.9%) is computed over entries that publish reports (n = 4,007), while `resolved_not_green` (17.3%) is over all entries (n = 9,413). Over all unresolved patches the first is 1,396/5,250 = 26.6%. The two strings sit side by side in numbers_test.json and should not be compared as they are.

Everything else the two texts state as a number is in results/numbers_test.json verbatim (132 of its 165 strings appear in the paper, 131 in the README) or is one of the constants checked in sections 7 and 8. The related-work paragraph (arXiv identifiers, 2,614 and 9,374 trajectories, 19 agents) was not checked here.

## 10. Files

- [reproduce_independent.py](reproduce_independent.py): the independent recomputation (no import from `src/lastword`). `python reproduce_independent.py [REPO] --seeds K --fe-boot B --scheme present|all`.
- [reproduction_numbers.csv](reproduction_numbers.csv): the full comparison table, one row per value.
- [compare_to_repo.py](compare_to_repo.py (not included in this folder; kept with the audit session)): builds that table from the recomputed values and the repo's files.
- [posthoc_scan.py](posthoc_scan.py (not included in this folder; kept with the audit session)) and [reproduce_scan_based.py](reproduce_scan_based.py (not included in this folder; kept with the audit session)): own second pass over the raw Verified trajectories and its statistics.
- [spotcheck_extraction.py](spotcheck_extraction.py (not included in this folder; kept with the audit session)) and [spotcheck_extraction.json](spotcheck_extraction.json (not included in this folder; kept with the audit session)): extraction spot-check and its per-trajectory result.
- [recomputed.json](recomputed.json (not included in this folder; kept with the audit session)) and [recomputed_scan.json](recomputed_scan.json (not included in this folder; kept with the audit session)): every recomputed value.
