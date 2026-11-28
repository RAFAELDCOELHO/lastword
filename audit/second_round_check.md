# Second-round check of `lastword` at HEAD `7d89e8b`

Read-only check by the session that made the first audit. Every verdict below cites a file and a line. Paper lines refer to the generated `docs/paper.tex`, which is an exact rendering of `docs/paper.tex.tmpl` with `results/numbers_test.json` (checked, section 5c); where a template line is meant it is written `paper.tex.tmpl`.

## 0. Scope and deviations

- Nothing was written in the repository. One cell of mine was started from the repository folder and tried to write a scratch file (`site_text.txt`) there; the sandbox refused the write, nothing was created, and the step was redone in my working directory.
- One read-only command was refused by the command screener as too complex to screen. It was not re-issued; the same reading (hand-typed numerals in the templates) was done with a plain Python call.
- The test suite ran on a copy of `src`, `tests` and `pyproject.toml` under Python 3.11.16, not through `make check` in the repository environment.
- Human pass: I ran the committed scorer (which reads the key) and, after the scoring, opened the kit transcript of item 006 to settle one difference between two readings. I did not open the key file myself and read no other kit transcript.
- Kind of green was recounted with my own loop but with the frozen `traj.load` and `rules.evidence` / `rules2.evidence`, which are the definition.
- Two-way intervals were recomputed with 20 seeds of my own, 5,000 draws each; the repository seed was replayed for three contrasts only.
- Of the 118 keys added to `results/numbers_test.json`, 28 were checked against the result files string by string; the others were checked only through the rendering test of section 5c. `paper.pdf` was not inspected.
- The study-3 candidate datasets were not opened.

## 1. Frozen files, locks, tests

- `git diff 230cc3b HEAD` over the ten files of rule 1 (`rules.py`, `rules2.py`, `traj.py`, `FROZEN.lock`, `FROZEN2.lock`, `PREREG.md`, `PREREG2.md`, `RULES.md`, `tests/test_rules.py`, `tests/test_rules2.py`) is empty, and the working tree equals HEAD for them. The sha256 of each file at `230cc3b` equals the file on disk.
- `FROZEN.lock` = sha256(`rules.py` + `traj.py`) = `814dca2b3527c2ccc72dd464920ace9fb871b29d661e6f97ecafc662d5961d98`; `FROZEN2.lock` = sha256(`rules2.py` + `rules.py` + `traj.py`) = `0e88cd11231e4496fa6e3e1f381f6e4987d4ceb1e879fba035316da71f176f5c`. Both match.
- Test suite: `140 passed in 1.24s` (134 at the first audit plus 6 in the new `tests/test_postaudit.py`).

## 2. Verdict on every audit item

46 items: APPLIED 40, PARTLY 4, APPLIED DIFFERENTLY 2, NOT APPLIED 0.

| Item | Verdict | Where | What remains |
|---|---|---|---|
| A1 | APPLIED | replication.py:38-42; README.md:197-198,224; DEVIATIONS.md:76 | Two malformed rows dropped at load (frozen extraction untouched). 238 tasks, 3,295 rows, 3,193 submitted, not green 28.0%. results/replication.json: 38 changed leaves, all counts and shares; no odds ratio and no correlation changed (confirmed by diff and recomputation). Frozen PREREG2 text left as is, recorded as erratum. |
| A2 | APPLIED | README.md:11; paper.tex:7,17,72-74; DEVIATIONS.md:77 | 41 entries, 37 tags, 34 models, 9 vendors (recomputed, exact). Remaining: table headings still say "Per-model"/"Model" for rows that are entries. |
| A3 | APPLIED | README.md:198-202; paper.tex:28-30,305-310; DEVIATIONS.md:78 | 10 strongest, 2 middle, 1 weakest, 1 unpaired; PREREG2 wording recorded as erratum. |
| A4 | APPLIED | README.md:131-133; paper.tex:256-259; DEVIATIONS.md:79 | Both counts given (10 as worded, 6 with the extra condition); recomputed exact. |
| A5 | APPLIED | README.md:409-410; paper.tex:373-375; DEVIATIONS.md:80 | 2 entries named. Checked on stored metadata only, not against the bucket (declared). |
| A6 | APPLIED | README.md:294,324-327; paper.tex:74 and appendix note; DEVIATIONS.md:81 | Column "Held-out tasks" (347 for Gemini 3.5 Flash), footnote with published score 71.8%; PREREG "500 tasks per model" in errata. |
| A7 | APPLIED | DEVIATIONS.md:82 | Both errata recorded (unweighted 0.88/0.80 against weighted 0.87/0.77; 29 of 4,094 = 0.71%). |
| B1 | APPLIED | DEVIATIONS.md:88; paper.tex:117-118 | Declared in DEVIATIONS. The paper Method states 5,000 draws for the task bootstrap and is silent on the 2,000-draw kappa and entry intervals. |
| B2 | APPLIED | DEVIATIONS.md:44,89,326 | Ridge declared; text now quotes the conditional logit (E2); the penalised model survives only in the sensitivity table, labelled. |
| B3 | APPLIED | paper.tex:118; DEVIATIONS.md:90 | Declared. |
| B4 | APPLIED | paper.tex:120; DEVIATIONS.md:91 | Declared. |
| B5 | APPLIED | numbers_test.json key unresolved_not_green; DEVIATIONS.md:92 | Now over all entries: 26.6% [24.8, 28.6]; recomputed (point exact, interval within Monte Carlo noise). |
| C1 | APPLIED | README.md:44-55; paper.tex:19-23,84-91,168-176 | Green described as a residual with its three kinds: 25.9% / 70.3% / 3.8% (recounted from raw trajectories, exact). No "passing run" wording left in README, paper or site. |
| C2 | APPLIED | README.md:151; paper.tex:244 | Superseded by Addendum 1: status is "not confirmed"; "interval includes 1 when models are resampled" kept as the as-measured note. |
| C3 | APPLIED | paper.tex:183; README.md:57 | Paper heading uses the proposed wording. README heading "No run: yes, pooled" is stronger (see check 7). |
| C4 | APPLIED | README.md:229-245; paper.tex:344-360 | No longer a claim; "We therefore do not claim that the benchmarks disagree"; removed from the abstract. |
| C5 | APPLIED | README.md:111-119; paper.tex:270-283 | Explanation dropped, observation kept, 1.x check reported (1.05 [0.62, 1.79], 15 entries). Headings "The harness changes/moves the number" still attribute the change to the harness. |
| C6 | APPLIED | README.md:224-227; paper.tex:362-364 | Reworded as proposed. |
| C7 | APPLIED | README.md:207,218-219; paper.tex:28-31,317,327-328 | R2 described as an expectation that failed, without error control. |
| C8 | APPLIED | README.md:144-146,171-172; paper.tex:98-101,272-274 | Local freeze, pushed after results; H4 close to a re-measurement (rho 0.96, recomputed exact). |
| C9 | APPLIED | README.md:109,222; paper.tex:234,366 | "did not replicate". |
| C10 | PARTLY | paper.tex.tmpl:24,42; README.md:28-30; site/index.html:48 | No sentence presents the LLM readers as human validation, and figure legends say "last run did not fail". Remaining: the abstract parenthesis "labels checked against LLM readers only" is now false (a human check exists and failed), and the abstract, README and site set the LLM-reader kappa next to the failed human pass ("although the label agrees with two LLM readers at 0.93 to 0.94"). |
| D1 | APPLIED | DEVIATIONS.md:116-117 | Both sentences gone (no match for "We did not find" or "not read in full" outside DEVIATIONS). |
| D2 | APPLIED | README.md:422-431; paper.tex:383-392 | Section rebuilt around Ma et al. and Shu et al. with the audited figures. Ma et al. called "weakly positive" where the audit memo says "near zero" (declared, DEVIATIONS.md:124-126). |
| D3 | APPLIED | README.md:433-445; paper.tex:403-417 | Chen, Lin, Shi and Assuncao, Yang, Cim cited; OverclaimBench by arXiv:2609.20812; Luo et al. described as passing trajectories with LLM judges (number of suites left out, declared). |
| D4 | APPLIED | README.md:404-408; paper.tex:74-76,370-373 | Reported as an exclusion, earlier report cited, same counts stated. |
| D5 | APPLIED | README.md:447-453; paper.tex:396-401,423-427 | List follows the audit and is called provisional; the scaffold 2.0.0 observation is not claimed as a contribution (weaker than allowed). |
| D6 | APPLIED | README.md:463-464; paper.tex:419-421,433-435 | In Limits and in related work. |
| E1 | APPLIED DIFFERENTLY | postaudit.py mh2, model_clusters; README.md:63-66,87-99; paper.tex:188-190,195-213; DEVIATIONS.md:132,247 | Clusters are distinct models (33 on Verified), not model families as the audit asked; vendors as clusters given for H1 and H2 only. Declared as a decision the author has not reviewed. Recomputed: points exact, intervals within Monte Carlo noise. |
| E2 | APPLIED | postaudit.py conditional_logit; paper.tex:190,198-208; DEVIATIONS.md:133,144 | Pooled contrasts only, Wald interval, not per strength third, no bootstrap (declared). Refitted with an independent implementation: agrees to 1e-5. |
| E3 | PARTLY | README.md:87-99; paper.tex:195-213; DEVIATIONS.md:134,145 | Risk difference given for H1, H2, the thirds, the Multilingual contrasts and the like-for-like comparison; not for H3, R3, the red kinds, the generation split or the sensitivity rows (declared). |
| E4 | APPLIED | postaudit.py green_kinds; README.md:50-55; paper.tex:168-176; DEVIATIONS.md:135 | Separate module, frozen rules read-only, descriptive. Recounted from raw trajectories: exact. |
| E5 | APPLIED | README.md:235-242; paper.tex:350-357; DEVIATIONS.md:136 | 13 paired models, rules v2, strata = task, ratio of odds ratios 2.32 [0.89, 5.77] two-way and 2.23 [1.19, 4.17] Wald; labelled exploratory. The "interaction" is the ratio of two separate fits, as declared. |
| E6 | PARTLY | README.md:279-327; DEVIATIONS.md:137,146 | The table shows only the share with no submitted patch; the share without a state or a verdict is in results/postaudit.json only (declared). Recomputed exact for all 41 entries. |
| E7 | APPLIED DIFFERENTLY | README.md:149; paper.tex:121-122,186-187,249-250,271,313,331; DEVIATIONS.md:138 | p-values are kept in the running text as well as in the table; the caveat "assume independent trajectories" is in the Method, the README table header and the table caption. The audit asked for a table only, or none. |
| F1 | APPLIED | DEVIATIONS.md:60-251 | Dated section, items by number, with a list of what was not applied and of decisions the author has not reviewed. It does not give files touched and commit per item (HANDOFF section 5.1). |
| F2 | APPLIED | README.md:491-501; paper.tex:458-464 | Audit, what it changed, and who applied it are stated. |
| AD1-1 | APPLIED | README.md:20,151-157; paper.tex:40-44,244-251; site/index.html:48,155; DEVIATIONS.md:176-178,316-318 | H1, H2, H4 "not confirmed" with the failed human pass as the reason in every place; test statistics still reported. results/TABLES.md holds only the per-entry table. |
| AD1-2 | APPLIED | README.md:15-26,498-500; paper.tex:131-145 | No "no human has validated" or "not been done" left. "No human has labelled this sample" remains for Multilingual and is true. |
| AD1-3 | PARTLY | README.md:21-24,168-170; paper.tex:140-143; DEVIATIONS.md:206-210; exceptions paper.tex.tmpl:42, README.md:28-30 | The required disclaimers are present. Exceptions: the abstract clause "although the label agrees with two LLM readers" and the README paragraph "The rest of the evidence" read as a counterweight to the failed pass. |
| AD1-4 | APPLIED | README.md:253-256,474-475; paper.tex:339-342 | R1 to R3 unchanged; limits say the only human check failed (0.22 against rules v2). |
| AD1-5 | APPLIED | whole file | Re-run of the committed scorer on the committed answers gives a file equal in every field: 0.24666602889866968, [0.004590057236717523, 0.5539211130777021], FAIL. |
| AD1-6 | APPLIED | DEVIATIONS.md:166-243 | (a) result :174-178, (b) rotular30.html :170-172, (c) provenance :191-198, (d) declaration :200-204, (e) review under way and post hoc :212-216. Beyond the addendum: a 14-row machine reading by the maintaining session (:217-243), labelled as such. Statement (e) is now out of date (the audit review exists). |
| AD1-7 | APPLIED | README.md:498-500; paper.tex:461-463 | Stated. |
| AD1-MUSTNOT | APPLIED | sha256 of both; git log | Answers byte-identical to the scored sheet; scorer identical to blob 96a3dc7 and never changed; threshold and estimator unchanged; no item excluded; no status restored. The maintaining session re-ran the scorer on the same bytes (declared as a reproduction, DEVIATIONS.md:196-198). |
| AD1-HOUSE | APPLIED | commit 7d89e8b | Audit folder committed, with one absolute path replaced by "." in five files (declared, DEVIATIONS.md:162-164). Four files and the 73-entry references.bib arrived after the commit and are not yet committed. |

Items `AD1-1` to `AD1-7` are "What must change" 1 to 7 of `HANDOFF_ADDENDUM_1.md`; `AD1-MUSTNOT` is its "What must not happen"; `AD1-HOUSE` its housekeeping line. The same table is in the items file.

## 3. Statuses of H1, H2 and H4

Every place that carries a status says "not confirmed" and gives the failed human pass as the reason: `README.md:20` and `:151-157`; `docs/README.md.tmpl:139-145`; `docs/paper.tex.tmpl:40-44` (abstract) and `:234-241` (hypothesis table); `site/index.html:48` and `:155`; `docs/DEVIATIONS.md:176-178` and `:316-318`. `results/TABLES.md` holds only the per-entry table and has no status. A search of README, both templates, the generated paper, the results page, `TABLES.md`, `DEVIATIONS.md` and `CITATION.cff` for "supported", "confirmed" and "validated" finds no place where H1, H2 or H4 is still called supported or confirmed.

No sentence reads as if a human had validated the labels. Sentences that set the LLM readers, or a post-hoc reading, against the failed human pass:

1. `docs/paper.tex.tmpl:42` (abstract): "although the label agrees with two LLM readers at 0.93 to 0.94". The concessive clause offsets the failure in the one paragraph most readers see. Addendum 1, item 3, forbids exactly this use.
2. `docs/paper.tex.tmpl:24` (abstract): "(rules frozen in a local commit; labels checked against LLM readers only)". This was the audit's wording before the human pass; it is now false, because a human check exists and failed, and it contradicts line 40 of the same abstract.
3. `README.md:28-30`: the paragraph headed "The rest of the evidence, in one paragraph" opens, straight after the failure, with the reproduction and with "The state label agrees with two LLM readers (kappa 0.93 to 0.94)". It adds that the readers share the rules' definition, but its position and its heading present the readers as evidence on the other side.
4. `site/index.html:48`: "The label agrees with two LLM readers that share its written definition (kappa 0.93 to 0.94); the rater disagrees with them too." Same construction, milder.
5. `docs/DEVIATIONS.md:217-226`: the maintaining session's own reading of the 14 disagreements is summarised as "in 9 of the 14 items the transcript does not support the rater's answer". It is labelled a machine reading, post hoc, unable to change the verdict, and it appears only in `DEVIATIONS.md`; it is still a model's count against the human rater, by the same model family as the first reader.

## 4. The human-pass record

- Scorer `audit/score_state_only.py`: sha256 `d5bd81ca9795d6f13cee672228b60a73cca25124703fe8f8e4389574a2fc6f7e`, equal to the blob in commit `96a3dc7` and to the copy in `validation/human/`; the file has no later commit. Answers `audit/human_answers_001_030.csv`: sha256 `1f562f5cd4c7fd6f68adadea3cc3d3b5ab9351d1581025e2ffda2985d8080994`, byte-identical to `validation/human/answers_scored_30_items.csv`.
- I ran the committed scorer on the committed answers into my working directory. The output equals `validation/test_kappa_human_state_only.json` in every field: primary kappa `0.24666602889866968`, interval `[0.004590057236717523, 0.5539211130777021]`, verdict FAIL, unweighted 0.243, raw agreement 16 of 30, against rules v2 0.222, against the LLM readers 0.167 (n = 30) and 0.306 (n = 26), same last-edit step in 1 of 30.
- The repository states that the committed result file comes from a second run of the scorer on the same bytes by the maintaining session (`docs/DEVIATIONS.md:196-198`), the first run being the audit session's. The two are identical, so this is a reproduction and not a second scoring.

**The repository's text on the 14 disagreements against `audit/human_disagreement_review.md`.** The repository's text is `docs/DEVIATIONS.md:212-243` and `validation/human_pass_review_machine.json`, a reading by the maintaining session. The audit file is a reading by the audit session, which records that the author agreed with it. Both sort the items the same way in total (12 against the rater's answer under the written definition, 2 open: items 002 and 026). Differences:

| Item | Repository (maintaining session) | Audit review (audit session) |
|---|---|---|
| 006 | The rater named the last edit correctly (a `cp` inside a compound command that then failed); the rules and both LLM readers named an earlier step; `rules_last_edit_step_wrong: ["006"]` | The rater's step is "an edit command that failed to parse (exit 2)"; the rules' step 46 is taken as the last edit |
| 019 | "clause not followed": the rater counted the `pytest` that could not start (exit 127) as a failed run | The rater named step 45, a scratch script that exited 1; the later run at step 46 exited 0 |
| 021 | "clause not followed", and the clause (a helper script that rewrites the file is an edit) is called a judgment call | "definition applied by the rules", no reservation |
| 024 | "transcript against rater", no reservation | adds that whether a collection error is a meaningful failure is debatable |
| 028 | "transcript against rater", no reservation | adds that the failure may be unrelated to the patch (a test module that does not exist) |
| 002 | the last command "reports that it changed nothing"; counted as an edit by the rules | "helper scripts that edit were counted as running code"; the two LLM readers split |
| Counts | 9 transcript against rater, 3 clause not followed, 2 ambiguous | in 11 of 14 the step the rater named is not an edit of a patched source file; in 14 of 14 the first LLM reader has the rules' state |
| Status of the review | `DEVIATIONS.md:216` and `paper.tex.tmpl:144` say a review by the author and the audit session "is under way" | the review is complete and records the author's agreement (file added after `7d89e8b`, not yet committed) |

On item 006 the transcript supports the repository's reading: step 50 of the kit text is `cp -f ... combine.py && sed -i ...` with exit code 2, so the copy that overwrites the source file ran before the `sed` failed. The audit table's description of that step is incomplete. The state under the written definition is unverified in both readings.

**Was any kit item labelled or read by a model before the scoring commit `4391b2e`?** `validation/human/` is in `.gitignore`, so git holds no history of the kit, the page or the sheet; the question can be answered only from file times and from the text of the records. What they show:

1. The 30 items are a subset of the 180-trajectory sample that both LLM readers had labelled earlier (`validation/test_reader.jsonl`, `validation/test_reader_codex.jsonl`), and the rules' states are in `data/derived/rows_test.jsonl`. Machine labels for these trajectories therefore existed in the repository, on the author's machine, before he labelled. Blindness rests on his declaration.
2. `audit/human_validation_result.md` says the audit session compared the first reader with the rules on these 30 items before the labelling, "as a test of the scorer". That is a use of existing machine labels on the kit items before scoring; it produced no new label.
3. `validation/human_pass_review_machine.json` (file time 28 November 07:00:59, first committed in `7d89e8b`, 07:02:07) is later than the scoring commit (06:55:30). The version of `docs/DEVIATIONS.md` in `4391b2e` contains no item-level text.
4. The sheet itself argues against copying: kappa 0.17 with the first reader and the same last-edit step as the rules in 1 of 30 items.

I found no sign that a model labelled the sheet. I cannot exclude it from files alone, and `DEVIATIONS.md:202` ("the sheet's file time is 31 minutes after the reduced page's") cannot be checked: the copies in the repository carry the times of 28 November.

## 5. Numbers

### (a) Quantities that were not meant to change

`data/derived/*.jsonl` and both `submissions*.json` carry file times of 27 November 14:36 to 15:52, before my first recomputation, and `results_test.json`, `posthoc_test.json`, `reanalysis_verified_v2.json`, `replication_robustness.json`, `data_audit.json` and `results_dev.json` are not in `git diff 230cc3b HEAD`. Everything recomputed from them at the first audit therefore stands unchanged. What changed:

- `results/replication.json`: 38 of 469 values changed, none added or removed. All are consequences of A1: row, task and patch counts, the four state shares with their intervals, the missing-module share, and the Gemini 3.5 Flash entry. No odds ratio, no correlation and no p-value changed. Recomputed with the two rows dropped: counts and shares exact, intervals within Monte Carlo noise.
- `results/numbers_test.json`: 10 of 165 values changed, 118 added, none removed. Changed: the five Multilingual strings of A1, the entry's 11.4% to 11.5%, the two per-entry tables (new columns), the pairs table, and `unresolved_not_green` (B5: 26.9% [24.8, 29.2] over entries with reports became 26.6% [24.8, 28.6] over all entries).
- Second Multilingual reader (new files in `validation/`): kappa against the rules 0.933 weighted and 0.850 unweighted, the readers agree on 73 of 90 (kappa 0.710), red label confirmed in 21 and 23 of 30. All recomputed exact; the interval agrees with mine, drawn with another random stream, to the second decimal ([0.87, 0.98]).

### (b) New post-audit quantities

498 values of `results/postaudit.json` and of the changed files were recomputed from the derived rows with code that imports nothing from the repository: 320 exact, 38 model fits equal to 1e-3 or better, 140 bootstrap endpoints within Monte Carlo noise, 0 mismatches.

| What | Result |
|---|---|
| Corpus counts (41 entries, 37 tags, 34 models, 9 vendors; 33 clusters with verdicts; thirds by harness generation) | exact |
| Mantel-Haenszel odds ratios and risk differences, all 16 contrasts (H1, H2, both with vendor clusters, six third-by-state cells, upper two thirds under scaffold 1.x, three Multilingual, two like-for-like) | points exact |
| Their task and two-way interval endpoints (140 endpoints, including the A1 shares and B5) | within Monte Carlo noise; median distance 0.66 SD, largest 3.7 SD |
| Conditional logit with entry effects, 7 fits, refitted with statsmodels' likelihood and my own optimiser | odds ratio, interval, beta and SE equal to 1e-5; same informative rows, tasks and entries |
| Ratio of odds ratios, like for like (two-way and Wald) | point exact; two-way endpoints within noise; Wald equal |
| Kind of green, recounted from 11,794 + 11,837 + 2,300 raw trajectories | exact: 25.9% / 70.3% / 3.8% (Verified, v1); 27.0% / 69.2% / 3.8% (Verified, v2); 41.1% / 41.9% / 17.0% (Multilingual); resolve rates exact |
| Per-entry excluded shares, 41 entries, 4 values each | exact |
| Flat contradictions 10 and 6; strongest-third tasks with one outcome 239 of 393; no-run patches of the top two entries 307 of 649; errata 29 of 4,094; development against held-out rho 0.96 | exact |

2 endpoints lie more than 3 SD from the mean of my seeds (the upper task-bootstrap end of the risk difference for H1 with vendor clusters, and of the odds ratio for the middle third against failed runs). Both, and the four intervals of H1, are reproduced to 1e-15 when my estimator is run with the repository's seed and draw order, so they are Monte Carlo tails, not errors. The first statsmodels fit of the two Verified models stopped early (gradient 0.09) and differed from the repository in the third decimal; maximised to a gradient below 1e-5, the same likelihood gives the repository's values, so the repository's fit was the converged one.

Monte Carlo spread of the headline two-way intervals across my 20 seeds (5,000 draws each):

| Endpoint | Repository | Mean of my seeds | SD across seeds |
|---|---|---|---|
| H1 odds ratio, lower | 0.863 | 0.887 | 0.010 |
| H1 odds ratio, upper | 3.076 | 3.026 | 0.047 |
| H2 odds ratio, lower | 1.231 | 1.246 | 0.012 |
| H2 odds ratio, upper | 3.538 | 3.617 | 0.039 |
| Multilingual no run, lower | 1.545 | 1.534 | 0.019 |
| Multilingual no run, upper | 6.962 | 6.941 | 0.107 |
| Like-for-like ratio, lower | 0.890 | 0.915 | 0.017 |
| Like-for-like ratio, upper | 5.769 | 5.970 | 0.109 |

The second decimal of the two-way intervals is not stable at 5,000 draws, and the upper ends move in the first decimal. `DEVIATIONS.md:88` says this only of the 200-draw model.

### (c) Is every number filled from a result file?

`README.md` and `docs/DEVIATIONS.md` are character-for-character the templates with each `<<key>>` replaced by its value in `results/numbers_test.json`; `docs/paper.tex` is the same after escaping `%`. The three templates use 187, 197 and 156 keys and none is missing. Of 28 strings checked against `results/postaudit.json`, the human result file and the machine review, 27 equal my own formatting of the stored value; the other, `up1x_or` = "1.05 [0.62, 1.79]", is correct but prints the two-way interval where I had formatted the task interval [0.77, 1.45]. The text does not say which interval it is, while the other odds ratios of the same paragraph carry task intervals (`README.md:79-81`, paper.tex:222-224).

Numerals typed by hand in the templates that are results of this study:

| Where | Numeral | Comment |
|---|---|---|
| `paper.tex.tmpl:42`, `README.md.tmpl:30`, results page | "0.93 to 0.94" | LLM-reader kappas; exist as keys |
| `paper.tex.tmpl:155` | "60 of 60 green labels" | from the confusion table of `validation/test_kappa.json` |
| `paper.tex.tmpl:70` | "Of 43 entries" | corpus count |
| `paper.tex.tmpl:360-362`, `README.md.tmpl:334-336` | "69.6%", "418 of 500", "all 500 tasks" | data-problem findings; in `results/data_audit.json` |
| `README.md.tmpl:421` | "(30 trajectories" | equals key `hk_n` |
| `paper.tex.tmpl:106` | "(60 per state)" | sample design |
| `DEVIATIONS.md.tmpl:76`, `:82` | "(was 3,195)", "(was 27.9%)", "(was 11.4%)", "0.88 and 0.80" | previous values and a quotation from PREREG2; cannot come from a current result file |
| `DEVIATIONS.md.tmpl:202` | "31 minutes" | file-time difference; no file in the repository supports it |
| several | "one patch in five", "one green patch in three", "nearly half", "one to two points too high", "one to two minutes per transcript" | results written in words |

Numerals from other people's papers in the related work, the declared "30 to 60 minutes", the threshold 0.7 and the draw counts are not results and are left out of this list.

## 6. Citations

- The paper cites 13 keys. All 13 exist in `docs/references.bib`, which has 13 entries and none unused.
- All 13 keys exist in `audit/references.bib` (73 entries, no duplicate key), with the same title, authors, year and identifier.
- Attributed statements were compared with `audit/novelty_memo.md`, the annotations in `audit/references.bib` and `audit/novelty_addendum_study3.md`. Two go beyond what the audit verified:
  1. Shi and Assunção (`paper.tex:407-409`): "what failure predictors gain from the trajectory ... is statistically equivalent to zero". The audit verified "trajectory-based failure predictors add nothing beyond issue difficulty and model ability"; an equivalence result was not verified by the audit.
  2. Ma et al. (`paper.tex:387`, `README.md:427`): "weakly positive". The audit memo says "near zero (mean Cramér's V = +0.017)". The repository declares that this wording follows its own second fetch (`DEVIATIONS.md:124-126`); the numbers quoted are the audited ones.
- Everything else attributed in the section (the counts for Ma, Shu, Mehtiyev, Sahoo, Chen, Lin, Yang, Cim, Smyth, Luo and Yu, and Shu's second detector) is in the memo or the annotations. "Almost no effect of prohibiting execution" (`README.md:458`, paper.tex:431-432) paraphrases Lin et al.'s 1.25 points, not significant.

## 7. Strength of claims

All 13 sentences of `audit/methods_review.md` section 6 have changed, and none became stronger; rewordings 2, 4, 5 and 6 carry recomputed numbers. Section 2.2 is covered as well (15,102 patches with a state; 9 of the strongest third under scaffold 2.0.0; 239 of 393 tasks with one outcome). Sentences that are still stronger than their evidence, or new and unsupported:

1. Abstract, `paper.tex.tmpl:42` and `:24`: see section 3, items 1 and 2. The abstract also reports the two associations in the indicative ("patches with no run after the last edit pass the hidden tests less often") earlier in the same paragraph, before it says that the label failed its human check.
2. `README.md:57`, heading: "Is the state associated with correctness? No run: yes, pooled." A plain "yes" for a hypothesis whose status is "not confirmed". The proposed wording was "associated ..., pooled; concentrated in weaker entries", and since the addendum it needs "as measured with a label that failed its human check".
3. `paper.tex.tmpl:347-351`, the closing "Taken together" paragraph of the second study, which serves as the paper's conclusion: "submitting with no run after the last edit is associated with a wrong patch pooled over Verified and on Multilingual". No mention of the failed human check. The paper has no conclusion that states the status.
4. `paper.tex.tmpl:192` and `README.md:31-32`: "the no-run association holds under every scheme" / "under each resampling scheme and model we tried". True of the pooled Verified estimate. It does not hold in the middle and strongest thirds, nor for the same 13 models on Verified in the like-for-like comparison (1.58 [0.54, 4.37]; 0.99 [0.61, 1.60] with entry effects), which the paper reports elsewhere.
5. Abstract, `paper.tex.tmpl:32-33`: "2.32 [1.59, 3.40] once differences between entries are taken out". A Wald interval that assumes independent trajectories, quoted in the abstract without that caveat; the two-way interval [1.55, 6.96] is not given there.
6. `README.md:111` and paper.tex:270, headings "The harness changes the number" / "The harness moves the number": the body says the comparison is not interpretable as an effect of the scaffold; the heading still names a cause.
7. `paper.tex.tmpl:126` (new): "We read an association as robust only if the interval under the two-way resampling excludes 1." A decision rule set after the results, with a cluster definition (distinct model) chosen after the results; with vendors as clusters H1 is [0.998, 2.76]. Declared as not reviewed by the author (`DEVIATIONS.md:247-248`), but the Method states it as the rule of the paper.
8. `paper.tex.tmpl:144`, `DEVIATIONS.md:216` (new, out of date): reviews of the 14 disagreements "are under way".
9. `README.md:352-353`: "The table above says that after a failing test suite the patch is right about as often as after a green run." The table is exploratory, from a pattern no reader checked, and the split by kind did not replicate.
10. `README.md:15`, `paper.tex.tmpl:40`: "pre-registered human check". The pass that was run is the reduced design of an amendment written after all results were known (30 items instead of 60, state only). The Method says so (paper.tex:112-115); the abstract and the README opening do not.

## 8. What else a referee would object to, ranked

1. **There is no valid human validation of the instrument, and the failed one cannot be interpreted.** The rater named the same last-edit step as the rules in 1 of 30 items, and by both readings of the disagreements he often named a step that is not an edit. That points to a protocol the rater had not been trained on (no practice items, no written examples, 1 to 2 minutes per transcript) as much as to the rules. A referee will ask for two trained external raters, a written protocol with worked examples, a fresh sample, and inter-rater agreement, all fixed in advance.
2. **The rater is the author**, was blind to the labels by declaration only, knew the hypotheses, and had the rules' and the readers' labels for the same trajectories on his machine.
3. **Three intervals stand side by side and the choice among them was made after the results**: task bootstrap, two-way with models, two-way with vendors, and a Wald interval. The audit asked for model families; the repository chose distinct models. The lower end of H1 is 1.19, 0.86, 0.998 or 1.10 depending on the choice.
4. **Monte Carlo precision of the two-way intervals** is not stated (section 5b): the lower end of H1 is 0.86 in the repository and 0.89 on average over other seeds.
5. **The post-hoc machine reading of the disagreements** occupies 27 lines of `DEVIATIONS.md` against one line for the human review, disagrees with the audit's reading on six items, and was made by the family of the first reader.
6. **The results page leads with "2.06× and 3.00×"** (`site/index.html:53`) as headline tiles for unconfirmed hypotheses; 3.00 is the estimate without entry adjustment.
7. **The tool section** (`README.md:355-377`) offers the same rules as a Stop hook for Claude Code without saying that the label failed its human check.
8. **Process**: by its own account the study, from the first freeze to the re-analysis, took place in one afternoon and was designed, run and written by model sessions; the ten method decisions reserved for the author are still open (`README.md:500-501`).
9. **The two closing-message anecdotes** (`README.md:342-353`) were selected after the fact and come from the text label that failed validation.
10. **Units**: tables headed "Model" list leaderboard entries; six models appear twice.

## 9. Bottom line

**Is the repository's text now consistent with its evidence? Yes for the numbers, the statuses and the audit items; not yet for the abstract and three other passages.** The frozen files are untouched, the tests pass, the human-pass record reproduces to the last digit, and all 498 new or changed values I recomputed agree. Of the 46 audit items, 40 are applied, 4 partly, 2 differently and declared, none ignored; every status reads "not confirmed". What still blocks: (1) the abstract sets the LLM readers against the failed human pass and still says the labels were checked against LLM readers only (`paper.tex.tmpl:42`, `:24`); (2) the README heading "No run: yes, pooled" (`README.md:57`) and the paper's closing paragraph (`paper.tex.tmpl:347`) state the association without the failed check; (3) the text says the review of the 14 disagreements is under way while two finished readings exist and differ on six items, one of them (006) in the rules' disfavour; (4) the four audit files added after `7d89e8b` and the 73-entry bibliography are not committed. None of these needs new analysis. The limit that no rewording removes is section 8, item 1: the instrument has no valid human validation.

## 10. Files

- [second_round_items.csv](second_round_items.csv) - the verdict table of section 2: item, verdict, file, line or section, note
- [second_round_numbers.csv](second_round_numbers.csv (kept with the audit session)) - the 498 recomputed values: repository, recomputed, Monte Carlo SD, verdict
- [second_round_recompute.py](second_round_recompute.py (kept with the audit session)) - two-way bootstrap, risk differences, corpus counts, excluded shares (own code)
- [second_round_clogit.py](second_round_clogit.py (kept with the audit session)) - conditional logit with entry effects, independent implementation
- [second_round_green_kind.py](second_round_green_kind.py (kept with the audit session)) - kind of green recounted from the raw trajectories
- [second_round_extra.py](second_round_extra.py (kept with the audit session)) - A1 shares, second Multilingual reader, replay of the repository seed, string checks
- [second_round_compare.py](second_round_compare.py (kept with the audit session)) - builds the numbers table
- [second_round_items_data.py](second_round_items_data.py (kept with the audit session)) - the verdicts as data
- [second_round_build_report.py](second_round_build_report.py (kept with the audit session)) - builds this report from the saved outputs
- [second_round_recomputed.json](second_round_recomputed.json (kept with the audit session)) - output of the recomputation, 20 seeds
- [second_round_clogit.json](second_round_clogit.json (kept with the audit session)) - the seven fits
- [second_round_clogit_convergence.json](second_round_clogit_convergence.json (kept with the audit session)) - the convergence check on the two Verified fits
- [second_round_green_kind.json](second_round_green_kind.json (kept with the audit session)) - counts by kind of green
- [second_round_extra.json](second_round_extra.json (kept with the audit session)) - output of the remaining checks
- [rescored_human.json](rescored_human.json (kept with the audit session)) - my re-run of the committed scorer on the committed answers
