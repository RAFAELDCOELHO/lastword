# Handoff addendum 4: second-round check and the last changes before the version is closed (28 November 2026)

The audit session checked the repository at HEAD `7d89e8b` against section 8 of `HANDOFF_AUDIT.md` and against addendum 1.
Full report: `audit/second_round_check.md`; item table: `audit/second_round_items.csv`.

## What the check found

- Frozen files byte-identical to `230cc3b`; both lock hashes match; 140 tests pass (run on a copy under Python 3.11.16, not
  through `make check`).
- 46 audit items: 40 applied, 4 partly (C10, E3, E6, addendum 1 item 3), 2 applied differently and declared (E1, E7), none
  ignored.
- H1, H2 and H4 read "not confirmed" in every place a status appears.
- The human-pass result file reproduces the scoring in every field; the answers are byte-identical.
- 498 new or changed values recomputed independently: 320 exact, 38 model fits equal to 1e-3 or better, 140 bootstrap
  endpoints within Monte Carlo noise, 0 mismatches. All 13 citation keys are in the verified bibliography.

Limits of the check: `docs/paper.pdf` was not inspected; of the 118 keys added to `results/numbers_test.json`, 28 were checked
string by string; two-way intervals were recomputed with 20 other seeds and the repository's seed replayed for 3 contrasts.

## A. Blocking: change these, then the version can be closed

| # | Where | What is wrong | Change |
|---|---|---|---|
| A1 | `docs/paper.tex.tmpl:42`, `docs/README.md.tmpl:28-30`, `site/index.html:48` | "although the label agrees with two LLM readers at 0.93 to 0.94" and the README paragraph "The rest of the evidence" set the LLM readers against the failed human pass | Report the two facts separately, without "although": the label agrees with two LLM readers that share its definitions; the one human pass failed its threshold; the first does not offset the second |
| A2 | `docs/paper.tex.tmpl:24` | "(labels checked against LLM readers only)" is now false | Say that the labels were checked against two LLM readers and against one blind human rater, and that the human check failed |
| A3 | `README.md:57` heading; `docs/paper.tex.tmpl:347-351` | "No run: yes, pooled." and the closing "Taken together" paragraph state the association with no mention of the failed check; the paper has no conclusion that states the status | Reword the heading (pooled association, concentrated in weaker entries, measured with a label that failed its human check); add the status of H1 to H4 and R1 to R3 to the closing paragraph |
| A4 | `docs/DEVIATIONS.md.tmpl:216`, `docs/paper.tex.tmpl:144` | The review of the 14 disagreements is said to be "under way" | It is complete. There are two post-hoc machine readings, the maintaining session's (`validation/human_pass_review_machine.json`) and the audit session's (`audit/human_disagreement_review.md`, with the author's statement that he agrees with it). They sort the items alike (12 against the rater's answer under the written definition; 2 open, items 002 and 026) and describe six items differently (002, 006, 019, 021, 024, 028; table in `second_round_check.md` section 4). Say which reading is whose, keep the differences visible, and give the machine reading no more space than the human result. Neither reading is an independent adjudication |
| A5 | Item 006 in that review | The two readings disagree on which step is the last edit: step 50 is `cp -f ... && \` + `sed -i '...` and exits 2 with "unexpected EOF while looking for matching `'`". The maintaining session records `rules_last_edit_step_wrong: ["006"]` | Do not state either reading as fact until it is tested. Test it in a scratch directory with a harmless command of the same shape (a `touch marker && \` line continued into a `sed` with an unterminated quote, run through `bash -c`) and record whether the first part runs. The audit session could not run this test: the platform held the command for approval. The state is unverified in every machine reading either way |
| A6 | `audit/` | Files added after `7d89e8b` are not committed | Commit `audit/` as it is: addenda 2, 3 and 4, `human_disagreement_review.md`, `study3_feasibility.md` (version 3), `novelty_addendum_study3.md`, `references.bib` (73 entries), `second_round_check.md`, `second_round_items.csv` |

## B. Sentences still stronger than their evidence (reword; no new analysis)

| # | Where | Change |
|---|---|---|
| B1 | `docs/paper.tex.tmpl:192`, `README.md:31-32` | "holds under every scheme" is true of the pooled Verified estimate only. It does not hold in the middle and strongest thirds, nor for the same 13 models on Verified in the like-for-like comparison. Restrict the sentence |
| B2 | `docs/paper.tex.tmpl:32-33` (abstract) | "2.32 [1.59, 3.40] once differences between entries are taken out" is a Wald interval that assumes independent trajectories. Say so there, or give the two-way interval from the result file instead |
| B3 | `README.md:111`, paper section heading near `paper.tex:270` | "The harness changes / moves the number" names a cause that the body says cannot be read off the comparison. Use a heading that describes the observation |
| B4 | `docs/paper.tex.tmpl:126` | "We read an association as robust only if the two-way interval excludes 1" is a rule set after the results, with clusters (distinct models) chosen after the results. Say that in the sentence, and print the vendor-cluster interval for H1 next to the model-cluster one. The audit asked for model families (E1); which clustering to prefer is an open decision for the author |
| B5 | `README.md:352-353` | "after a failing test suite the patch is right about as often as after a green run": exploratory, from a pattern no reader checked, and the split by kind did not replicate. Label it so or remove it |
| B6 | `README.md:15`, `docs/paper.tex.tmpl:40` | "pre-registered human check": the pass that was run is the reduced design of an amendment written after the results were known (30 items, state only). Say that where the phrase appears |
| B7 | Abstract | The two associations are stated in the indicative before the reader learns that the label failed its human check. Put the status first |
| B8 | `README.md:79-81`, paper near `paper.tex:222-224` (`up1x_or`) | Prints a two-way interval among odds ratios that carry task intervals; say which interval it is |
| B9 | `site/index.html:53` | Headline tiles "2.06x and 3.00x" for hypotheses that are not confirmed; 3.00 is the estimate without entry adjustment. Remove the tiles or label them |
| B10 | `README.md:355-377` (tool section) | Offers the rules as a Stop hook without saying that the label failed its human check. Add that |
| B11 | Tables headed "Model" | They list leaderboard entries, and six models appear twice. Head them "Entry" |
| B12 | `README.md:342-353` (two closing messages) | Say that they were selected after the fact and come from the text label that failed validation |

## C. Numbers typed by hand in the templates

Fill from result keys where a key exists ("0.93 to 0.94", "(30 trajectories", "60 of 60 green labels", "Of 43 entries",
"69.6%", "418 of 500"). `docs/DEVIATIONS.md.tmpl:202` says the answer sheet's file time is "31 minutes" after the page's: no
file in the repository supports it; either drop it or mark it as an observation that cannot be checked. State the number of
draws behind the two-way intervals and that their second decimals are not stable across seeds (lower end of H1: 0.86 with the
repository's seed, 0.89 on average over 20 other seeds).

## D. What no rewording removes (state it plainly in Limits)

1. The instrument has no valid human validation. One rater, who is the author; blind by his declaration only; he knew the
   hypotheses; machine labels for the same trajectories existed on his machine, and the audit session compared the first LLM
   reader with the rules on these 30 items before the labelling, as a test of the scorer. A nine-example training tab was
   available on the labelling page; whether it was used was not recorded. He named the same last-edit step as the rules in 1 of
   30 items. A referee will ask for two trained external raters, a written protocol with worked examples, a fresh sample and
   inter-rater agreement, fixed in advance.
2. Study, review and text were produced by model sessions within about two days; the ten method decisions reserved for the
   author are still open.

## E. Closing

When A1 to A6 are done and B and C are applied or each skipped item is listed with its reason, regenerate the documents, run the
tests, confirm that the frozen files are unchanged, and commit. Tagging, publishing and repository visibility are the author's
decisions. The author has decided that study 3 is future work and that there is no second human pass in this version
(addendum 3).
