# Novelty addendum for study 3

Prepared 27 November 2026. Scope: the three papers attached to the two candidate datasets, prior work that uses repeated runs of the same agent on the same task, and venue checks for the two closest prior works. Only papers and dataset cards were read; no trajectory or data file of either dataset was opened.

## Bottom line

The planned confirmatory claim, that within the same model and task an unverified run resolves less often than a green run, was not found in any retrieved work. Its two ingredients are both published. The dataset authors of candidate 2 already define a rule-based per-rollout label "no_write / verified / unverified" on these very trajectories ([Badertdinov and Golubev 2026](https://arxiv.org/abs/2611.17440)), and the within-model, within-task use of repeated runs to separate run-level from task-level signal is an established design ([EsfandyariDoulabi et al. 2026](https://arxiv.org/abs/2610.05572); [Srinivasan et al. 2026](https://arxiv.org/abs/2610.35971); [Shi and Assunção 2026](https://arxiv.org/abs/2611.08285)). Study 3 can be framed as the first test of the end-of-run verification state inside that design, not as a new label or a new design. For candidate 1 the dataset card documents an attempt-selection rule that must be handled in the pre-registration.

## (a) The three papers

| | [Badertdinov and Golubev 2026](https://arxiv.org/abs/2611.17440) (dataset 2 companion) | [Slinko et al. 2026](https://arxiv.org/abs/2610.09633) (dataset 1 companion) | [Badertdinov et al. 2025](https://arxiv.org/abs/2505.20411) (benchmark paper) |
|---|---|---|---|
| Resolves; read depth | v1, 18 pp.; read in full | v2, 21 pp.; main text, Appendices E and H read, rest searched | v2, 40 pp.; Sections 3-5, Appendices G, H, J read, rest searched |
| Testing, verification, stopping | Rule-based parser with a "formal test execution" operation (Section 3.1, p. 3). Metrics: formal-test invocations; "unproductive tail" = actions after the final counted write or passing test (Section 3.2, p. 4). "Termination after write: no_write, verified, or unverified; verification requires a passing formal-test event after the anchor" (Table 6, p. 12), and a boolean "unverified termination" for rollouts "that modified repository files without a subsequent passing formal test" (Appendix C.1, p. 13). Case study of "verification stopping policies" (Appendix D.3, pp. 16-17) | Nothing. Outcomes are resolve rate, cost and QA answer accuracy by prompt condition (Section 4, pp. 3-4; Appendix H, p. 17) | Nothing measured. The task prompt tells the agent to "Rerun your reproduce script and confirm that the error is fixed!" (Appendix J.1, p. 32) and an explicit submit command ends the session (Appendix I, pp. 24-25) |
| Exit codes | Used: a write counts only with "no nonzero exit, failed test, or execution error" (Table 6, p. 12) | Not mentioned | Not mentioned |
| Verification before submission related to resolution | No. The prevalence of the unverified label is not reported, and outcomes are excluded from the behavioural features by design (Section 4.3, p. 7). The authors list as a limitation that "matching on per-task outcomes would give a stricter comparison" (Section 5, p. 8) | No | No |
| Repeated runs of the same model on the same task | Five runs per task are averaged before task-level comparison (Section 3.2, p. 4) and split into halves for a same-stack null control (Section 3.4, p. 5; Appendix B, p. 13). No comparison of resolved against unresolved runs within a model-task unit | Three runs per model and condition, shown as means with min-max whiskers; "no comparison carries a significance test" (Section 5, p. 4) | Five runs per model "using different random seeds" for SEM and pass@5 (Section 3.2, p. 7; Appendix J, p. 30) |
| Selection or retry of runs | Corpus described as "complete execution trajectories" without a definition (Section 3, p. 2); "most model-task configuration executed across 5 independent rollouts" (Appendix F, p. 18); 97.04% of split replicates support all six metrics (Appendix B, p. 13). No retry rule stated | Not stated in the paper | Not stated |

Two differences from lastword's definitions matter. The dataset authors' "verified" requires a passing formal test, so a run whose last execution is a passing reproduction script is "unverified" for them and "green" for lastword. And their label has no separate state for a failed last run.

The same paper bears on the second planned claim. An eight-feature profile that includes unverified termination retrieves the deployed stack across disjoint repository halves with 85.1% top-1 recall, and the four "sequence and verification" features alone reach 56.8% (Appendix C.2, Table 7, p. 14); a separate profile retrieves it across languages with 90.3% (Table 8, p. 15). Stability of verification-related behaviour across task sets within one benchmark and scaffold is therefore published. Stability of the unverified share across different benchmarks was not found.

### Dataset cards

The cards were read as metadata. For candidate 1 ([SWE-TaskFlow runs card](https://huggingface.co/datasets/JetBrains-Research/SWE-TaskFlow-SWE-Bench-Pro-Trajectories)): 25,200 rows; "Every task was attempted until Harbor recorded a scored result, with a bounded number of retries for infrastructure failures"; when several attempts exist the row is the earliest attempt that finished without an exception and has a reward, otherwise, after at least five agent-error exits with reward 0, the latest such attempt, otherwise the latest attempt. Split+QA run N reuses Split run N for 445 of 700 tasks, so those rows are the same agent runs. In 315 single_prompt records three of the four models received the prompt with escaped newlines. The card lists an `exit_status` column ("Submitted", "LimitsExceeded") and does not say whether per-command return codes are recorded.

For candidate 2 ([SWE-rebench leaderboard trajectories card](https://huggingface.co/datasets/nebius/SWE-rebench-leaderboard-trajectories)): 27,348 trajectories, 52 configurations; five runs per task except a two-run effort panel and four configurations that miss 1-4 trajectories; scaffolds are a common "swelike" scaffold and four agentic CLIs, not mini-SWE-agent. The schema has `run {index, attempt, retry_number}`, `attempt_start` / `attempt_end` events, `evaluation.evaluation_matches_selected` and a per-tool-result `exit_code`. Retries and a selection step therefore exist, and neither the card nor the two papers states the rule.

Consequence for a within-task comparison: in candidate 1 the three runs per unit are selected attempts, with agent-error attempts replaced when a later attempt finished cleanly. If erroring attempts differ in verification state or outcome from clean ones, the within-unit contrast is estimated on a filtered population. In candidate 2 the direction of any such filter is unknown until the authors' rule is obtained.

## (b) Repeated-run designs, dataset use

The within-unit design is ALREADY PUBLISHED; its application to the verification state is NEW (provisional: not found).

[EsfandyariDoulabi et al. 2026](https://arxiv.org/abs/2610.05572) define a unit as a (model, task) pair, decompose pooled AUROC of failure predictors into within-unit and cross-unit parts on repeated-attempt corpora, and report a pre-registered same-unit conditional-logit ranker (p. 9). More than 99.93% of the pairs behind pooled AUROC are cross-unit (abstract); within-unit AUROC of generic behavioural features rises from 0.509 at one turn to 0.598 at ten (p. 15). [Srinivasan et al. 2026](https://arxiv.org/abs/2610.35971) compute a within-task AUC on 147,002 traces and find it near 0.50 at 20k tokens for features that include test invocations, at a point where 87.51% of runs in the primary corpus had already run a test command (pp. 2-4). [Shi and Assunção 2026](https://arxiv.org/abs/2611.08285) use a conditional logit within issue. None of these conditions on what happened after the last edit; all examine early prefixes or whole-trajectory scores. [Bjarnason et al. 2026](https://arxiv.org/abs/2602.07150) (ten runs of six configurations), [Mehta 2026a](https://arxiv.org/abs/2603.25764) (five runs, submit rate against resolve rate), [Banerjee and Raichura 2026](https://arxiv.org/abs/2608.13598), [Rubia and Pafka 2026](https://arxiv.org/abs/2609.33812) and [Mehta 2026b](https://arxiv.org/abs/2602.11619) use repeated runs for variance or consistency, not for a behaviour-outcome contrast within unit. [Yang et al. 2026a](https://arxiv.org/abs/2611.22901), already in the bibliography, preregisters a replication on 386 repeated runs for stopping rules.

Two published quantities set expectations for power. Outcomes cluster strongly within task: the intraclass correlation is 0.713 to 0.815 across four settings ([Srinivasan et al. 2026](https://arxiv.org/abs/2610.35971), Table I, p. 3), and only 21.9% to 40.6% of units contain both a resolved and an unresolved run ([EsfandyariDoulabi et al. 2026](https://arxiv.org/abs/2610.05572), Table 1, p. 7). A within-unit estimate rests on that minority, and with three runs per unit the share will be smaller than with ten.

Prior use of the candidate datasets: for candidate 1 only its own paper was found; for candidate 2 only [Badertdinov and Golubev 2026](https://arxiv.org/abs/2611.17440). OpenAlex lists no work citing 2611.17440 and one citing 2610.09633 (a benchmark of research-agent sessions, judged from its title and not retrieved). [EsfandyariDoulabi et al. 2026](https://arxiv.org/abs/2610.05572) and [Srinivasan et al. 2026](https://arxiv.org/abs/2610.35971) use a different Nebius corpus (OpenHands with one model on 6,306 SWE-rebench tasks), not the leaderboard trajectories.

## (c) Venues of closest works

OpenReview and ACL Anthology were not reachable: both requests were blocked by the sandbox network allowlist and were not repeated. From reachable sources, [Ma et al. 2026](https://arxiv.org/abs/2605.18332) and [Shu et al. 2026](https://arxiv.org/abs/2607.06184) are each a single arXiv version (v1) with no comment, journal reference or DOI in the arXiv record, no Crossref record under their titles, and only an arXiv location in OpenAlex. Cite both as preprints.

## Framing for study 3

Sentences the evidence supports:

1. "To our knowledge no prior study tests, within the same model and task across repeated runs, whether the verification state at the end of the run predicts resolution."
2. "The within-unit design follows EsfandyariDoulabi et al. and Srinivasan et al.; the unverified label is close to the 'unverified termination' indicator of Badertdinov and Golubev, from which ours differs in counting any passing execution, not only a formal test, and in separating a failed last run."
3. "Prior within-unit analyses found run-level signal near chance for early-prefix features; we test a late, specific signal."

Sentences study 3 must not contain:

1. Any claim to introduce a verified/unverified label for SWE-rebench trajectories, or to be the first rule-based behavioural analysis of that dataset.
2. "First within-task, within-model design" or "first use of repeated runs to separate run-level from task-level effects".
3. "Independent runs" for candidate 1 without stating the attempt-selection rule; any count that treats Split+QA rows as separate from Split rows for the 445 reused tasks.
4. "Not verifying causes failure." The design removes task and model differences, not run-level confounders such as how far the run got.
5. "The unverified share is stable across benchmarks" as a new idea without citing the profile-retrieval result, or without stating that benchmark, scaffold and prompt change together between the candidate datasets and the bash-only leaderboard.
6. "Previously unanalysed data" for candidate 2.

Points for the pre-registration, each of which follows from a source above:

1. Fix the handling of `status` and `exit_status` (candidate 1) and of `attempt`, `retry_number` and `evaluation_matches_selected` (candidate 2) before any trajectory is read, and ask the candidate 2 authors for their selection rule.
2. Restrict the confirmatory test on candidate 1 to the single-turn condition; multi-turn conditions have a patch checkpoint per turn, so "last source edit before submission" is not one moment.
3. State the estimator for units with three or five runs and declare that only mixed-outcome units are informative.
4. Treat the authors' released parser and annotated subset as data: comparing labels with theirs is a useful validation, to be done after the freeze.
5. The candidate 2 scaffold is not mini-SWE-agent, so the rule set needs a frozen adaptation tuned on a development split.

## Read depth and search record

Read in full or by section: the three papers in (a); [EsfandyariDoulabi et al. 2026](https://arxiv.org/abs/2610.05572); [Srinivasan et al. 2026](https://arxiv.org/abs/2610.35971); both trajectory-dataset cards; the task-dataset card of candidate 1 was searched by keyword. Abstract and opening pages only: [Mehta 2026a](https://arxiv.org/abs/2603.25764); [Banerjee and Raichura 2026](https://arxiv.org/abs/2608.13598). Abstract only: [Rubia and Pafka 2026](https://arxiv.org/abs/2609.33812); [Mehta 2026b](https://arxiv.org/abs/2602.11619). One workshop paper found earlier by DOI (10.1145/3844178.3844642, "Same Task, Different Fate: Population Structure in Trajectory-Based Analyses of Coding Agents") has a Crossref record without abstract; it was not read and is not in the bibliography.

Search: 12 further arXiv API queries restricted to 2024-2026 on repeated runs, run-to-run variation, within-task designs and the two dataset names; OpenAlex forward citations of five papers (84 new titles screened); Crossref and OpenAlex title lookups for venues. DBLP, Semantic Scholar, OpenReview and ACL Anthology were not searched. "Not found" verdicts are provisional on that coverage.
