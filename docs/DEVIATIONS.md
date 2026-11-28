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
- **Intervals.** One effect per entry and per task (a dummy-variable logistic model with a ridge
  penalty of 1e-3 on every coefficient, task bootstrap with 200 draws): 1.43 [1.07, 1.85] and 1.60 [1.27, 1.99].
  This model has since been replaced in the text by a conditional logit (see the audit section). Mantel-Haenszel with entries resampled instead of tasks: [1.03, 2.46] and [1.33, 3.19].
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

## Changes after the independent audit of 27 November 2026

A separate session with no part in building the study audited the repository at commit `230cc3b`.
It recomputed the numbers with code written from the documents (by its report, 5,100 values, all
reproduced within Monte Carlo noise except one count that the text did not define), reviewed the
method and searched the literature. Its memos use the item numbers below. Everything in this section was done
after both held-out sets had been read. Nothing here is pre-registered, and none of it changes the
status of H1 to H4 or R1 to R3 except to qualify it. The frozen files (`rules.py`, `rules2.py`,
`traj.py`, both lock files, `PREREG.md`, `PREREG2.md`, `RULES.md` and the two rule test files) are
unchanged; their errors are recorded here as errata. New code: `src/lastword/postaudit.py`
(`results/postaudit.json`), with oracle tests in `tests/test_postaudit.py`.

### A. Factual corrections

| Item | Correction |
|---|---|
| A1 | Multilingual has 238 held-out tasks, not 240. Two files of the Gemini 3.5 Flash entry are named `<task>.js-<n>.js-<n>` and the file name was taken as the task id. Both rows had no verdict and counted as green patches; under its real id one of them is a development-split task. They are now dropped when the rows are loaded (`replication.load_mtest`); the frozen extraction is untouched. Submitted patches 3,193 (was 3,195), not green 28.0% [25.6, 30.5] (was 27.9%), that entry 11.5% (was 11.4%). No odds ratio and no correlation changed. |
| A2 | "41 models" was wrong: 41 leaderboard entries, 37 distinct model tags, 34 distinct models after merging the six same-model pairs, 9 vendors. |
| A3 | "14 strong entries" was wrong, and so is PREREG2's "all 14 entries are models from the stronger part of the Verified leaderboard" (erratum). By this repository's own strength thirds the Verified partners are 10 strongest, 2 middle (Claude 4.5 Haiku, Gemini 3 Pro) and 1 weakest (GPT 5 mini); GPT 5.2 Codex has no partner. No result file gives R2 for the strongest entries alone. |
| A4 | Flat contradictions: the sentence that defined them (closing text says tests pass right after a run whose exit code and test summary both show failure) yields 10. The reported 6 also requires that the closing text admits no problem; that condition was only in `stats.py`. Both counts are now given. |
| A5 | Bucket folder with a different letter case: 2 entries (Kimi K2 Instruct, Qwen3-Coder 480B/A35B Instruct), not one. Checked on the stored metadata; not re-checked against the bucket. |
| A6 | The per-entry table now shows, per entry, the held-out tasks with a trajectory and the share with no submitted patch. Gemini 3.5 Flash: trajectories for 347 of 393 held-out tasks, published score 71.8%. PREREG's "500 tasks per model" is an erratum. |
| A7 | Errata to frozen documents. PREREG2 quotes development kappas 0.88 and 0.80; those are the unweighted values (0.88 and 0.80; weighted 0.87 and 0.77), while the held-out kappa is reported weighted. RULES.md says `edit_undetected` is "about 0.5% on development tasks"; the rows give 29 of 4,094 (0.71%) of submitted patches. |

### B. Details that were only in the code

| Item | Detail |
|---|---|
| B1 | Bootstrap draws: 5,000 for the pre-registered task bootstrap and for the two-way intervals added here; 2,000 for the entry-resampled intervals of `posthoc.py` and for the kappa intervals; 200 for the dummy-variable logistic model, whose second decimals are therefore not stable. Nor are the second decimals of the two-way intervals at 5,000 draws: the audit's second-round check redrew them with 20 other seeds and obtained, for the lower end of H1 ([0.86, 3.08] here), 0.89 on average, and upper ends moved in the first decimal (`audit/second_round_check.md`, section 5b). |
| B2 | That logistic model has a ridge penalty of 1e-3 on every coefficient, the effect of interest included. The text now quotes a conditional logit instead (item E2). |
| B3 | For a quantity of a single entry, the task bootstrap resamples the tasks present in that entry's rows, not all 393. |
| B4 | The Cochran-Mantel-Haenszel test uses the continuity correction. |
| B5 | `unresolved_not_green` in `numbers_test.json` was computed over entries that publish reports while `resolved_not_green` was over all entries. It is now over all entries (26.6% [24.8, 28.6]). Neither is used in any text. |

### C. Claims weakened

C1: "submitted on a passing run" became "the last program run after the last edit failed or did
not exist", and green is described as a residual, with its three kinds. C2: H1 was reworded
to "supported under task resampling; interval includes 1 when models are resampled too"; since the
human pass its status is "not confirmed". C3: "the agent's own evidence
predicts correctness" became "having run code after the last edit is associated with correctness".
C4: "the two benchmarks disagree about strong models" is no longer a claim; the like-for-like
comparison is reported as exploratory (item E5). C5: the missing modules under scaffold 2.0.0 are
reported as an observation, not as an explanation; we also detect no association among the
stronger entries under scaffold 1.x (1.05 [0.62, 1.79], 15 entries, 11 of them from
the middle third). C6: "a stable trait
of the model and its harness" became "similar on two benchmarks run with nearly the same harness".
The second reader the audit found missing has since read the sample (above). C7: R2 is described
as an expectation that failed, not as a test. C8: the first freeze is described as a local commit
pushed only after the results existed, and H4 as close to a re-measurement (not-green shares of
the same entries on development and held-out tasks correlate at 0.96). C9: "false lead"
became "did not replicate". C10: every statement of validation says "LLM readers"; the figure
legends say "last run did not fail". The paper's title changed from "What Coding Agents Know Right
Before They Submit" to "What a Coding Agent's Last Run Showed When It Submitted".

### D. Related work

D1: the sentence "We did not find a study that..." was wrong and is gone, with the line saying the
cited papers were not read in full. D2: the section is rebuilt around the two closest prior works
(Ma et al., arXiv:2605.18332; Shu et al., arXiv:2607.06184). D3: it cites the other studies of the
same leaderboard data and the concurrent work on stopping, and OverclaimBench by its arXiv
version. D4: the duplicated entry is reported as an exclusion, with the earlier public report
(`amnry/swe-bench-token-waste`). D5: the list of what this study adds follows the audit's, and
says that it is provisional. D6: weak hidden tests (arXiv:2603.00520) are in Limits. Only the 13 works in `docs/references.bib` are cited; each
identifier was resolved and its title and authors checked twice, by the audit and by a separate
automated fetch from this session. Two descriptions follow that second check where it was more
cautious than the audit's memo: Ma et al.'s effect is called "weakly positive", as the paper does,
and the number of benchmark suites in Luo et al. is not stated.

### E. Analyses added (not pre-registered, on data already read)

| Item | Analysis | Result |
|---|---|---|
| E1 | Intervals that resample tasks and models at once. Entries of the same model (same metadata tag, or paired by this study) form one cluster: 33 clusters on Verified among entries with verdicts. 5,000 draws, weights multiplied. | H1 [0.86, 3.08], H2 [1.23, 3.54]; Multilingual: R2 [1.30, 3.87], no run [1.55, 6.96], failed run [0.20, 2.26]. With vendors as clusters: H1 [0.998, 2.76], H2 [1.34, 6.03]. |
| E2 | Conditional logistic regression conditioning on the task, one effect per entry, Wald interval from the observed information. It is not bootstrapped; the interval treats trajectories as independent given task and entry. | Verified: failed run 1.40 [1.10, 1.78], no run 1.56 [1.29, 1.89]. Multilingual: R2 1.68 [1.23, 2.30], no run 2.32 [1.59, 3.40], failed run 0.70 [0.36, 1.35]. |
| E3 | Mantel-Haenszel risk difference, in points, with the two-way interval, for H1, H2, the strength thirds and the Multilingual contrasts. Not added for the red-kind, generation and sensitivity rows. | H1 +4.1 [-1.4, +10.6], H2 +8.0 [+2.1, +14.8]; Multilingual no run +12.8 [+4.9, +24.1], failed run -2.5 [-12.6, +6.9]. |
| E4 | Kind of green: the last run of every green trajectory read again with the frozen rules' own `evidence` function (rules v1 on Verified, v2 on Multilingual). Descriptive. | Verified: test summary without failures 25.9%, other program exiting 0 70.3%, masked exit code and no summary 3.8%. Multilingual: 41.1%, 41.9%, 17.0%. |
| E5 | The two benchmarks like for like: the 13 paired models, rules v2, strata = task on both sides. Tasks and entries are specific to a benchmark, so the model with a benchmark-by-state interaction separates into two fits; the interaction is the ratio of their odds ratios. | Mantel-Haenszel: Verified 1.58 [0.54, 4.37], Multilingual 3.67 [1.40, 9.16] (two-way intervals); ratio 2.32 [0.89, 5.77], tasks and models resampled with each model drawn once for both benchmarks. Conditional logit: 0.99 [0.61, 1.60] and 2.20 [1.48, 3.27]; ratio 2.23 [1.19, 4.17] (Wald, assumes independent fits). The first ratio's interval includes 1. |
| E6 | Per entry, the share of trajectories left out of the state shares: a column of the per-entry table; `results/postaudit.json` also holds the share without a state or a verdict. | |
| E7 | The Cochran-Mantel-Haenszel p-values are kept, in the text and in the hypothesis table; the method section and the table caption say that they assume independent trajectories. | |

### Not applied, or applied in part

- The crossed random-effects model the audit recommends (random task, random entry slope) was not
  fitted: it needs a dependency this project does not have, and the audit did not fit it either.
- The conditional logit was not fitted per strength third, and has no bootstrap interval.
- The risk difference is not printed for H3, R3, the red kinds and the generation split; per
  entry, only the share with no submitted patch is printed (the share without a state or verdict
  is in `results/postaudit.json`).
- Not added from the audit's memo: the correlation of R1 with vendors as units, and the count of
  informative strata behind the Multilingual failed-run estimate.
- An independent review of these changes (a different model, read-only) found no error in the new
  estimators and asked for the corrections that are now in: the first column of the estimates
  table used a second set of bootstrap draws; the benchmark comparison rested on overlapping
  intervals instead of the interval of the ratio; and several sentences were still stronger than
  their numbers.
- The audit's exploratory values used 2,000 draws, other seeds and entries as clusters; the values
  here are recomputed in the pipeline and are not identical to them.
- The strength thirds still come from published scores, which include held-out outcomes.
- Two result files of the first report (`replication_robustness.json`,
  `reanalysis_verified_v2.json`) were written by one-off scripts that were never committed.
  `postaudit.py` now recomputes every value the text takes from them and `report.py` refuses to
  render if one differs; all match. The files themselves are kept as first written.
- The audit's memos and scripts are in `audit/`, committed as the audit session left them except
  for one thing: an absolute path on the author's machine, which appeared once in each of five
  files, is replaced by `.` (the repository root).

### The human pass: failed

Design, fixed before any label existed: [AMENDMENT_HUMAN.md](AMENDMENT_HUMAN.md) (30 of the 60 kit
items, the three state questions only, one scoring with `audit/score_state_only.py`, committed and
pushed in `96a3dc7`). The author labelled items 001 to 030 from
`validation/human/rotular30.html`, a reduced view of the kit page built by the audit session (the
same transcripts in the same order, the three state questions only).

Result (`validation/test_kappa_human_state_only.json`): primary kappa, weighted to the population
mix, **0.25 [0.00, 0.55]**; unweighted 0.24; the same state on 16 of 30 items; threshold 0.7;
verdict FAIL. **H1, H2 and H4 are reported as not confirmed**, as PREREG.md and the
amendment say, whatever the agreement with the LLM readers was. The test statistics stay reported,
as for H3.

| Rules say | Human says: unverified / red / green |
|---|---|
| unverified | 3 / 2 / 6 |
| red | 1 / 2 / 3 |
| green | 1 / 1 / 11 |

Items per rules' state: 11 / 6 / 13. Also computed by the scorer, not decisive: kappa of the
human against rules v2 0.22; against the two LLM readers 0.17 and 0.31 (n = 26); the
human's last-edit step equals the rules' in 1 of 30 items. On the same thirty items the
first LLM reader and the rules give the same state in 29 of 30.

Provenance. The single scoring was run by the audit session on 27 November 2026 on the sheet the
author sent as final (`audit/human_answers_001_030.csv`, sha256 `1f562f5cd4c7...`); its record is
`audit/human_validation_result.md`. In that session the two checks that the scorer on disk was the
committed one could not read git, and the scoring went ahead on the on-disk file; the identity was
established the next day from a shell (the committed blob and the file have the same sha256, and
the file has no later commit). On 28 November the session that maintains this repository ran the
committed scorer again on the same bytes, before opening the sheet, and obtained an identical
result file. That is a reproduction of the one scoring, not a second scoring.

Rater's declaration, as recorded by the audit session: he labelled the items alone, without asking
any language model about any item and without opening the key, and reports 30 to 60 minutes for
the thirty items. A check made after
scoring found the sheet well formed (thirty complete rows, every step number inside its
transcript), so the result is not an export artefact.

What it does and does not show. The human reading disagrees with the rules and with both LLM
readers, which agree with one another. One rater, who is the author, on thirty items at one to two
minutes per transcript, with a wide interval: this does not show that the rules are wrong. The two
LLM readers are prompted with the rules' own definitions: their agreement does not validate the
rules in the human's place. Nothing was re-scored, no answer was changed, no item was excluded.

Two post-hoc readings of the 14 disagreements exist, and the review is complete.
Both were made after the scoring, unblinded, by language-model sessions working from the rules'
own written definition. Neither is an independent adjudication; neither can change the verdict
above or restore "supported"; any later rating is reported next to this result, not instead of it.

- **The audit session's reading**: `audit/human_disagreement_review.md`. The author was shown it
  on 28 November 2026 and stated that he agrees with it.
- **The maintaining session's reading** (the same model family as the first LLM reader; made on
  28 November with the author's approval): `validation/human_pass_review_machine.json`.

The two sort the items alike: in 12 the rater's answer does not follow from the
transcript under the written definition, and 2 (items 002 and 026) are
left open. They describe six items differently:

| Item | Maintaining session | Audit session |
|---|---|---|
| 002 | the last command reports that it changed nothing; the rules count it as an edit | helper scripts that edit were counted as running code; the two LLM readers split |
| 006 | first read the `cp` in the rater's step as executed, so the rater's step right and the rules' wrong; withdrawn after the test below | its review read the syntax error as stopping the whole command; its second-round check leaned to the other reading |
| 019 | the rater counted a `pytest` that could not start (exit 127) as a failed run | the rater named a scratch script that exited 1; a later run exited 0 |
| 021 | the clause that decides it (a helper script that rewrites the file is an edit) is a judgment call | definition applied by the rules, no reservation |
| 024 | transcript against the rater, no reservation | whether a collection error is a meaningful failure is debatable |
| 028 | transcript against the rater, no reservation | the failure may be unrelated to the patch (a test module that does not exist) |

Item 006, tested on 28 November 2026. The step the rater named is `cp -f ... && \` continued into
a `sed -i '...` whose quote never closes (exit 2, shell syntax error). A harmless command of the
same shape (`touch marker && \` continued into a `sed -i '` with an unterminated quote) ran no
part of the list under every shell tested (bash 3.2.57, sh, dash, zsh; the container's later bash
was not tested), so the maintaining session withdrew its first reading; details are in its file.
Which earlier step is the last edit is not adjudicated. The state is unverified in every machine
reading.

### Second-round check and the author's closing decisions (28 November 2026)

The audit session checked the repository at `7d89e8b` against its first list
(`audit/second_round_check.md`, `audit/HANDOFF_ADDENDUM_4.md`). By its report: frozen files
byte-identical, 140 tests passing, 46 audit items of which 40 applied, 4 partly and 2 differently
and declared, 498 new or changed values recomputed with 0 mismatches. It asked for the changes
below. None is a new analysis; no number changed.

| Item | Change |
|---|---|
| A1 | The agreement with the LLM readers and the failed human pass are reported as two separate facts, with no "although", and the text says that the first does not offset the second (abstract, README opening, results page). |
| A2 | The abstract no longer says "labels checked against LLM readers only": two LLM readers and one blind human rater, and the human check failed. |
| A3 | The README heading "No run: yes, pooled" is reworded; the paper gets a section "Status of the hypotheses" (H1 to H4, R1 to R3) in place of the closing paragraph. |
| A4 | The review of the disagreements is described as complete, with each reading attributed (above); the item table of the maintaining session's reading is no longer printed here, only in its file. |
| A5 | Item 006 tested (above). |
| A6 | `audit/` committed as the audit session left it (addenda 2 to 4, its reading of the disagreements, the study-3 feasibility note and its prior-work addendum, the 73-entry bibliography, the second-round check). |
| B1 | "Holds under every scheme" is restricted to the pooled Verified estimate, with the cases where it does not hold named. |
| B2 | The abstract gives the two-way interval for the Multilingual no-run estimate instead of the Wald one. |
| B3 | The headings "The harness changes / moves the number" describe the observation instead of naming a cause. |
| B4 | The "robust only if the two-way interval excludes 1" rule is stated as set after the results, with clusters chosen after the results; the vendor-cluster interval for H1 is printed next to the model-cluster one. |
| B5 | The sentence "after a failing test suite the patch is right about as often as after a green run" is removed. |
| B6 | "Pre-registered human check" now says that the pass run is the reduced design of an amendment written after the results were known. |
| B7 | The abstract states the failed human check before any association. |
| B8 | The estimate for the stronger entries under scaffold 1.x says which interval it carries (tasks and models resampled). |
| B9 | The results page's headline tile with the two odds ratios is replaced by the kappa of the human pass. |
| B10 | The tool section says that the label failed its human check. |
| B11 | The per-entry tables are headed "Entry" and say how many models have more than one entry (the addendum's "six models appear twice" is not exact: one of the six has three entries). The two tables that pair one model across harness versions or benchmarks keep "Model": each of their rows is one model. |
| B12 | The two closing messages are labelled as picked after the fact from a text label that failed validation. |
| C | Filled from result files: the LLM-reader kappas, the 30 trajectories, the green labels confirmed by the first reader, the number of listed entries, the published score of the entry with an all-unresolved table, and the entry with partial verdicts. The "31 minutes" between two file times is dropped: no file in the repository supports it. The number of draws and the instability of the second decimal of the two-way intervals are stated (item B1 of the first list, above). |
| D | Limits now say plainly that the instrument has no valid human validation and why the one pass cannot be read as a clean test, and that study, review and text were produced by model sessions within about two days. |

Not changed, with the reason: "(60 per state)", "all 500 tasks" and the previous values quoted
in item A1 of the first list are design constants or quotations, not current results; results
written in words ("one patch in five", "one green patch in three", "nearly half", "one to two
points too high") are left as words; "500 trajectory files", "107 development tasks" and "393 held-out tasks" are
sizes of the benchmark and of the split; the numbers quoted from the audit's own files (its counts
of items and recomputed values, "0.89 on average over 20 other seeds", the planning numbers of the
third study) are quotations and are attributed where they appear. Of the two statements about
cited papers that the check found to go beyond what the audit verified, Shi and Assunção's is now
worded as the audit verified it, and Ma et al.'s "weakly positive" stays, as declared in section D
above; neither was in the audit's list of changes. `docs/paper.pdf` is rebuilt from the template
and was not inspected by the audit.

The author's closing decisions (`audit/HANDOFF_ADDENDUM_3.md`):

1. **No third study in this paper.** A study of repeated runs of one model on one task, on other
   public trajectories, is future work. `audit/study3_feasibility.md` holds planning numbers from
   development tasks only (no held-out row was read): by that note the frozen rules v2 run
   unchanged on that format, but a manual reading of 40 development rows found the state resting
   on a misreading in 12; the within-model, within-task odds ratio on development rows is 1.22
   [0.63, 2.36]; and the simulated power of a held-out test is 19%, 53%, 79% and 93% for true odds
   ratios of 1.25, 1.5, 1.75 and 2.0 (1,000 simulations). None of these is a result of this study, and the candidate
   datasets were not downloaded or opened by the session that maintains this repository.
2. **No second human pass in this version.** Kit items 031 to 060 stay unlabelled. A second,
   external human rater remains open; the one human pass made failed its threshold.
3. **The version is closed as it stands:** two studies, the failed human validation reported as
   such, H1, H2 and H4 not confirmed, H3 not confirmed, the replication's verdicts as
   pre-registered.

### Decisions in this section that the author has not reviewed

1. The cluster for the two-way intervals is the distinct model; the audit asked for model
   families, and with vendors as clusters the interval for H1 is [0.998, 2.76] against
   [0.86, 3.08]. Which clustering to prefer is open.
2. An association is called robust only if its two-way interval excludes 1 (a rule set after the
   results).
3. The two malformed Multilingual rows are dropped, not renamed.
4. Green is split into three kinds using only what the frozen rules already compute.
5. The paper's title was changed.
6. The wording of the second round (the reworded headings, the order of the abstract, the paper's
   "Status of the hypotheses" section) is the maintaining session's.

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
blind reader, below the pre-set 0.7. By the pre-registered rule H3 is **not confirmed**; its
test statistic is reported as measured (odds ratio 2.16 [1.52, 3.14], Holm p = 6.5e-06). Claim rates are reported as
unvalidated.

The blind reader was an LLM. The human pass named in the pre-registration was done and scored on
27 November 2026 under the reduced design and failed; see "The human pass" above. By the
pre-registered rule H1, H2 and H4 are **not confirmed** either.

## Sensitivity of the confirmatory results

| Check | Result | As reported |
|---|---|---|
| H1 with tracebacks and timeouts counted as red | odds ratio 1.47 [1.17, 1.86] | 1.52 [1.19, 1.97] |
| H1 with strata = task only (no ability tier) | 1.86 [1.48, 2.35] | 1.52 [1.19, 1.97] |
| H2 with strata = task only | 2.91 [2.44, 3.48] | 2.06 [1.72, 2.48] |
| H1 / H2, dummy-variable logistic model (ridge 1e-3, 200 draws) | 1.43 [1.07, 1.85] / 1.60 [1.27, 1.99] | 1.52 [1.19, 1.97] / 2.06 [1.72, 2.48] |
| H1 / H2, conditional logit with entry effects (Wald) | 1.40 [1.10, 1.78] / 1.56 [1.29, 1.89] | 1.52 [1.19, 1.97] / 2.06 [1.72, 2.48] |
| H1 / H2 intervals, entries resampled (2,000 draws) | [1.03, 2.46] / [1.33, 3.19] | task bootstrap |
| H1 / H2 intervals, tasks and models resampled (5,000 draws) | [0.86, 3.08] / [1.23, 3.54] | task bootstrap |
| H1 / H2 intervals, tasks and vendors resampled | [0.998, 2.76] / [1.34, 6.03] | task bootstrap |
| Reader agreement, scaffold 1.x entries only | kappa 0.90 (n=117) (unweighted) | 0.91 (all, unweighted) |
| Reader agreement, scaffold 2.x entries only | kappa 0.93 (n=63) (unweighted) | |

## Rule changes before the freeze

All of these were made on the 107 development tasks, driven by disagreements with the blind reader
on two development samples (45 and 90 trajectories): a script written and run in the same command
was not counted as a run; `rm` of scratch files was counted as an edit; `git apply <file>` was not
counted as an edit; `conda run -n env python` and `./script.py` were not recognised as runs;
"No module named pytest" was counted as a failed run; `py_compile` was counted as a run. The
development-sample agreement is therefore optimistic and is not reported as validation.
