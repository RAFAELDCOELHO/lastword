# Handoff: independent audit of `lastword` (27 November 2026)

For the agent session that maintains this repository. The author (Rafael) asked for an audit by a
separate session with no part in building the study, and asked that its findings be handed back
here to be applied. This file says what was found, what to change, what not to touch and how the
result will be checked. Everything it cites is in this folder.

Audited state: HEAD `230cc3b` (the audit started at `43a77c9`; the one commit in between adds only
`src/lastword/humanpage.py`).

## 1. Verdict in five lines

1. **The numbers reproduce.** Code written from the documents, importing nothing from
   `src/lastword`, recomputed 5,100 values from all derived rows: 4,237 identical, 862 within
   bootstrap or permutation noise, 1 mismatch against the paper's wording. Extraction re-run on
   328 + 328 + 112 sampled raw trajectories gave identical rows; 134 of 134 tests pass; both lock
   files match the rule files.
2. **The novelty is narrower than the draft says.** Two uncited works already measure, with rules,
   whether an agent validated after its last edit and relate it to resolution.
3. **H1 is not robust; H2 is.** When entries as well as tasks are resampled, the interval for green
   against red includes 1; the one for green against no-run does not (audit's exploratory values).
4. **The "benchmarks disagree about strong models" headline compares unlike things** and was never
   tested; on like-for-like models most of the gap goes away.
5. **"Green" is not "tests passed"**, and no human has validated any label yet.

## 2. Files in this folder

| File | What it is |
|---|---|
| `reproduction_report.md` | Independent recomputation: scope, every mismatch, and section 9, the statements the result files do not support |
| `reproduction_numbers.csv` | The 5,100 values: where stated, repository value, recomputed value, verdict |
| `reproduce_independent.py` | The recomputation script (`python audit/reproduce_independent.py . --seeds K`) |
| `novelty_memo.md` | The four cited works checked from full text; claim-by-claim prior work; section (c), what the paper may and may not claim |
| `references.bib` | 62 verified entries; a comment in each says how it was verified and how deeply it was read |
| `methods_review.md` | Referee memo: ranked threats, freeze audit, section 2.2 and section 6 (sentence-by-sentence rewordings), unseen-data inventory, model recommendation |
| `exploratory_checks.py`, `green_evidence.py`, `exploratory_checks_output.txt` | Code and output behind the memo's exploratory numbers |
| `score_state_only.py` | Scorer for the reduced human pass (`docs/AMENDMENT_HUMAN.md`). The author runs it, once |

Files that `reproduction_report.md` names as "not included" stayed with the audit session.

## 3. Rules that cannot bend

1. **Frozen files stay byte-identical:** `src/lastword/rules.py`, `rules2.py`, `traj.py`,
   `FROZEN.lock`, `FROZEN2.lock`, `docs/PREREG.md`, `docs/PREREG2.md`, `docs/RULES.md`,
   `tests/test_rules.py`, `tests/test_rules2.py`. Errors found in the frozen documents are recorded
   as errata in `docs/DEVIATIONS.md`, not edited in place.
2. **Nothing designed after the data was read becomes confirmatory.** Every analysis added below is
   labelled "added after an independent audit, not pre-registered, on data already read", in the
   paper and in `DEVIATIONS.md`. It cannot change the status of H1 to H4 or R1 to R3 except to
   qualify it.
3. **No number is typed by hand.** Changes go into `docs/*.tmpl`, `report.py` and the analysis
   modules; the documents are regenerated. Do not copy the audit's exploratory numbers into the
   paper: recompute them in the pipeline (they used 2,000 draws and other seeds).
4. **No claim is strengthened.** Where this file and the audit memos differ in strength, the weaker
   wording wins.
5. **No citation is added that is not in `references.bib`** unless it is verified the same way
   (identifier resolves, title and authors match, the cited statement was read in the source).
   Entries marked abstract-only may support only what the abstract says.
6. **The human pass belongs to the author** (section 6). Do not label, pre-label, hint at, or
   discuss any of the 60 kit items; do not open `validation/human/KEY_do_not_open.json`; do not run
   the rules or `lastword.show` on kit items; do not read the author's answers before he has
   exported them and the scorer has run. Labels produced by a model are a machine reading and must
   never be reported as human.
7. **Do not download or open the candidate data for study 3** (section 7).

## 4. Corrections

### A. Factual errors (fix; details in `reproduction_report.md` section 9)

| # | Where | What is wrong | Fix |
|---|---|---|---|
| A1 | Paper, README, PREREG2 text | "240 held-out tasks" on Multilingual. Only 238 are real tasks: two rows of the Gemini 3.5 Flash entry carry malformed ids taken from file names (`mrdoob__three.js-25687.js-25687`, `mrdoob__three.js-26589.js-26589`); both lack a verdict and are counted as green submitted patches; the true id of the first is a development-split task | Normalise or drop the two rows in a declared post-freeze fix, regenerate the Multilingual shares (submitted patches 3,195 becomes 3,193), state it in `DEVIATIONS.md`. Odds ratios and R1 are not affected according to the audit; confirm |
| A2 | Title, abstract, README | "41 models" | 41 leaderboard entries; 37 distinct model tags, 34 after merging the six same-model pairs |
| A3 | Abstract, section 5, PREREG2 | "14 strong entries" | By this repository's own strength thirds the Verified partners are 10 strongest, 2 middle (Claude 4.5 Haiku, Gemini 3 Pro) and 1 weakest (GPT 5 mini); GPT 5.2 Codex has no partner. Say so; no result file gives R2 for the strongest entries alone |
| A4 | Paper "What agents say", README | "6" flat contradictions. The sentence that defines them yields 10; 6 needs a further condition that exists only in `stats.py` (the closing text admits no problem) | State the condition, or report both counts |
| A5 | Paper section 6, README | "One entry's metadata names a bucket folder that does not exist" | Local metadata and the first fetch log show two entries with a letter-case difference (Qwen3-Coder 480B, Kimi K2 Instruct). Check and correct the count |
| A6 | Per-model table | Gemini 3.5 Flash "Resolved 80.7%" | That entry has 441 trajectories (347 of 393 held-out tasks); the rate is over those and its published score is 71.8%. Footnote it; PREREG's "500 tasks per model" goes to the errata |
| A7 | Errata to frozen documents | PREREG2 quotes development kappas 0.88 and 0.80, which are the unweighted values (weighted: 0.87 and 0.77) while held-out kappa is reported weighted; RULES.md says `edit_undetected` is about 0.5% on development tasks, the rows give 29 of 4,094 submitted patches (0.71%) | Record in `DEVIATIONS.md` |

### B. Details that exist only in code (declare each, or change and say so)

| # | Detail |
|---|---|
| B1 | Bootstrap draws: the pre-registration says 5,000; entry-resampled and kappa intervals use 2,000 and the fixed-effects model 200 |
| B2 | The "logistic model with one effect per entry and per task" has a ridge penalty of 1e-3. Unpenalised, Multilingual green against unverified is 2.57, not the printed 2.56 |
| B3 | The task bootstrap for single-entry quantities resamples only the tasks present in that row set |
| B4 | The Cochran-Mantel-Haenszel test uses a continuity correction |
| B5 | `numbers_test.json`: `unresolved_not_green` and `resolved_not_green` are computed over different entry sets (used in no text; fix or drop) |

### C. Claims to weaken (`methods_review.md` sections 2.2 and 6 give a rewording for each of 13 sentences)

The values quoted here are the audit's exploratory ones; recompute before printing.

| # | Current claim | Required change |
|---|---|---|
| C1 | "not submitted on a passing run" / "last run passed" | The last program run after the last edit failed or did not exist. On Verified held-out, 27.3% of green rows end on a passing test summary and 65.5% on some other program that exited 0; a masked exit code with no summary is green by default (3.8% of green on Verified, 17.0% on Multilingual) |
| C2 | H1 "supported pooled" | Supported under task resampling only. Two-way (task and entry) resampling: H1 1.52 [0.91, 2.68], H2 2.06 [1.26, 3.36], Multilingual no-run 3.00 [1.56, 6.82] |
| C3 | "The agent's own evidence predicts correctness" | Having run code after the last edit is associated with correctness, pooled; concentrated in weaker entries |
| C4 | "The two benchmarks disagree about strong models" | Not like for like (strongest third with task-by-third strata against all 14 entries with task strata, no entry adjustment; two entries supply 47.3% of Multilingual no-run rows). Same 13 models, rules v2, same estimator: 1.58 against 3.67; with the entry as unit: 0.92 [0.72, 1.18] against 1.80 [1.15, 2.80]. The difference was never tested. Remove it as a headline |
| C5 | "One harness version ran with a broken environment" as an explanation | Almost every scaffold 2.0.0 trajectory hit a missing module at least once; whether that prevented test runs was not measured, and the absence of an effect for stronger entries also holds under scaffold 1.x (1.07 [0.80, 1.45], 11 entries). Keep the observation, drop the explanation |
| C6 | "a stable trait of the model and its harness" | Similar on two benchmarks under nearly the same harness version (13 models); it moved by up to 31 points between harness versions; second reader still missing |
| C7 | "A second, pre-registered study ... tested that" | R2 was a stated expectation with an estimate, not a tested hypothesis; report it as a prediction that failed |
| C8 | "the freeze is a commit that precedes any held-out result" | True locally (lock 14:33:44, first held-out rows after it), but the first freeze was pushed only at 15:15:54, after results existed. H4 is closer to a re-measurement than a test: per-entry not-green share on development and held-out tasks correlates at 0.964 |
| C9 | "the split of failed runs by kind was a false lead" | "did not replicate" |
| C10 | Any wording that reads as human validation | Two LLM readers that share the rules' definitions. See section 6 for what may be said after the human pass |

### D. Related work and framing (`novelty_memo.md` sections (b) and (c))

1. Delete "We did not find a study that ..." and the closing line that the cited papers "were not
   read in full" (the four were read for the audit).
2. Rebuild the section around measurement, with an explicit contrast to the two closest works:
   Ma et al. (arXiv:2605.18332; 64,380 Verified runs including 16,522 mini-SWE-agent bash-only
   trajectories from 33 LLMs; test-after-modify against resolution, near zero and unstable in sign)
   and Shu et al., TraceProbe (arXiv:2607.06184; frozen rule-based detector of no validation after
   the last source write, 61.8% on Verified, re-applied to SWE-Bench Pro).
3. Cite the other studies of the same leaderboard data (Chen et al. arXiv:2602.07900; Lin et al.
   arXiv:2606.26978; Shi and Assunção arXiv:2611.08285) and the concurrent stopping studies
   (Yang et al. arXiv:2611.22901; Cim et al. arXiv:2611.14960). Cite OverclaimBench by its arXiv
   version (arXiv:2609.20812). Correct the description of Luo et al. (five suites, passing
   trajectories only).
4. The duplicated leaderboard entry was reported before (repository `amnry/swe-bench-token-waste`,
   created 2026-09-20, which analyses the same 41 entries and 20,441 attempts). Report it as an
   exclusion, cite that report, and say how this corpus relates to that one.
5. What the paper may claim as its own: the three-way state from recorded exit codes (no run,
   failed run, other); rules frozen before held-out tasks were read, with pre-registered
   hypotheses; task-stratified estimates reported with the checks that weaken them; the
   pre-registered Multilingual study including the failed predictions; the cross-benchmark rank
   correlation; the scaffold 2.0.0 environment observation. Every "new" verdict is provisional:
   DBLP, Semantic Scholar, ACL Anthology and OpenReview were not searched, and 19 of the 48 arXiv
   entries were checked from the abstract only.
6. Add to Limits: hidden tests on Verified pass some wrong patches (SWE-ABS, arXiv:2603.00520), so
   "resolved" is itself noisy.

### E. Analyses to add (each labelled as in rule 2; `methods_review.md` section 5)

| # | Analysis |
|---|---|
| E1 | Two-way bootstrap intervals (tasks and entries, entries clustered by model family) next to the task-bootstrap intervals for H1, H2 and R2 |
| E2 | Conditional logistic regression conditioning on task, with entry effects, in place of the penalised dummy-variable model |
| E3 | Mantel-Haenszel risk difference beside every odds ratio |
| E4 | Kind of green (passing test summary; other program exiting 0; masked exit code without summary), computed in a new module that reads the frozen rules' output without changing them; descriptive only |
| E5 | The like-for-like benchmark comparison on the 13 paired models, with a benchmark-by-state interaction, reported as exploratory |
| E6 | Per entry, the share of rows excluded from the shares (no submitted source patch, no verdict, residual states) |
| E7 | Keep the CMH p-values only in a table headed "assumes independent trajectories", or drop them |

### F. Record keeping

1. A dated section in `docs/DEVIATIONS.md.tmpl`: "Changes after the independent audit of
   27 November 2026", listing every item above that was applied, by its number.
2. `README` "Who did what": add that an independent audit took place, what it changed, and that
   its findings were applied by this session.

## 5. What to return

1. A change log: item number, files touched, commit.
2. The items not applied, each with the reason.
3. Regenerated `README.md`, `docs/DEVIATIONS.md`, `docs/paper.tex` and `docs/paper.pdf`.

## 6. Reserved for the author (do not do, do not prepare answers for)

1. **The blind human pass.** Design fixed in `docs/AMENDMENT_HUMAN.md`: the author alone labels kit
   items 001 to 030, state questions only, then runs `audit/score_state_only.py` once. The amendment
   and the scorer were committed as `96a3dc7` (27 November 2026, 18:18), before any label existed. If the primary kappa
   is at least 0.7 the paper may say that the state label agreed with one blind human rater (the
   author) on 30 trajectories; below 0.7, H1, H2 and H4 are reported as not confirmed. Until the
   scorer has run, the paper says "no human validation".
   For the labelling the author uses `validation/human/rotular30.html`, a reduced view built by the audit
   session from the kit page: the same transcripts for items 001 to 030 in the same order, questions 1 to 3
   only, question 3 disabled when question 2 is answered "no". Record this in `DEVIATIONS.md` with the result.
2. The ten open method decisions at the end of `PREREG.md` (six) and `PREREG2.md` (four).
3. Publication decisions and any message to the SWE-bench maintainers.

## 7. Study 3 (do not start)

A third, pre-registered study on unseen data is planned. Candidates, read at the level of dataset
cards only: `JetBrains-Research/SWE-TaskFlow-SWE-Bench-Pro-Trajectories` (mini-SWE-agent on
SWE-Bench Pro, 4 models, 3 runs) and `nebius/SWE-rebench-leaderboard-trajectories`. The audit
session is checking feasibility on development tasks only; the hypotheses, the split and the
decision rules will be written with the author and committed before any held-out row is read.
Until that document exists in this repository, do not download, open or summarise either dataset.

## 8. How the result will be checked

1. `make check` passes, and `git diff 230cc3b -- <files of rule 1>` is empty. Lock hashes:
   `FROZEN.lock` `814dca2b3527c2ccc72dd464920ace9fb871b29d661e6f97ecafc662d5961d98`,
   `FROZEN2.lock` `0e88cd11231e4496fa6e3e1f381f6e4987d4ceb1e879fba035316da71f176f5c`.
2. The audit's recomputation is run again; quantities that were not meant to change still match.
3. Every sentence listed in `methods_review.md` section 6 has changed, and none became stronger.
4. Every citation key in the paper exists in the bibliography, and every number in the paper comes
   from a result file through `report.py`.
5. `validation/human/` shows no sign of machine labelling.

## 9. Limits of the audit itself

- Recomputation: the final script was not re-run for the main seed after two command-line options
  were added (stored values come from the preceding version, same statistics code); the test suite
  ran under Python 3.11.16, not the repository's environment; 82 interval endpoints used in no text
  were not recomputed.
- Methods review: all its numbers are exploratory, on data already read, with 2,000 draws; one of
  eight planned conditional-logit fits was interrupted; the crossed random-effects model was
  recommended, not fitted. Its section 7 and Appendix A were removed at the author's decision
  because they had been added by a step that ran without his approval.
- Literature: uneven read depth and incomplete search coverage, as stated in D5.
