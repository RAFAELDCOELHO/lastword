# Study 3 feasibility: can the frozen rules v2 read SWE-Bench Pro trajectories?

Date 2026-11-27. **Every number below is computed on DEVELOPMENT tasks only** (project rule `int(hashlib.sha256(instance_id.encode()).hexdigest(), 16) % 5 == 0`, the exact expression of `lastword.rules.split`). They are development numbers for planning and a power estimate, not results. The only held-out quantity reported is the number of rows per file.

## 0. Deviations and blocked actions

- One command was held by the platform ("safety check could not run, needs the user's approval"): a compact re-print of dataset B's structure counters. I did not re-issue it. Its content was recovered by reading the saved output of the earlier cell that had already run; one table from that output, exit-code presence broken down by tool, was too long to read back and is replaced by the overall count plus examples (section 8).
- huggingface.co redirects file downloads to `us.aws.cdn.hf.co`; that host was not on the allowlist, access was requested and granted.
- The adaptor check reads 40 sampled rows by eye **and** compares all 57,206 commands of all 1,740 development rows programmatically.
- Power simulation: 1,000 simulated held-out sets per scenario, each with a 1,000-draw task bootstrap (not 5,000) to keep run time down. The power table in section 7 is the output of the saved script run with its defaults (seed 20261127). A first version of this report took the table from an interactive session: the first four rows were the same, the others differed by at most one percentage point, and it listed a development-size scenario that the script does not produce (removed).
- Dataset B: only rows of the common scaffold (`swelike-py`, `swelike`) on development tasks were loaded; `resolved` was never loaded. The error-type tally covers the first 1,500 of 4,804 development trajectories.

## 1. Recommendation

1. **Mechanically, yes: rules v2 run unchanged on dataset A.** The `messages` column is the same mini-swe-agent 1.1 / OpenAI Responses format that the frozen loader `traj.py` already reads (it was written for the scaffold 2.4.x leaderboard entries). The adaptor only rebuilds the document `traj.load` would have read and calls the frozen `traj.parse`; rules2.py, rules.py and traj.py are untouched and their hash equals FROZEN2.lock. 0 of 1,740 development rows raise an error; every command, exit code and output agrees with an independent reconstruction by call id.
2. **Whether the labels mean the same thing here is not established, and my reading says it needs a validation gate before any hypothesis is tested.** In 12 of the 40 rows I read, the state rests on something the definitions exclude (compile-only `go test`, a linter or type-checker started by path, a script that only reads files or `patch.txt`, a dry-run `git apply --check patch.txt` taken for an edit). Simple pattern counts put such cases at roughly a fifth of development rows (section 5; the patterns can overlap). A blind-reader kappa on development rows, with the pre-set threshold, should come before the pre-registration is frozen; if it fails, the honest options are a pre-registered rules v3 tuned on development rows only, or dropping the dataset.
3. **Power for a within-model, within-task comparison is the limiting factor.** Development has 176 model x task cells with at least one green and one unverified run, but only 34 of them also differ in outcome; the rest resolve in all runs or in none. Held-out (555 tasks, 3.83 times development) should give about 674 discordant cells and about 110 to 130 informative ones. The development odds ratio is 1.22 [0.63, 2.36]. With a task bootstrap the held-out test has 19% power at an odds ratio of 1.25, 53% at 1.5, 79% at 1.75 and 93% at 2.0. A true effect of the size seen on development would most likely not be detected.

## 2. Data, manifest and how the split was enforced

- Dataset A: `JetBrains-Research/SWE-TaskFlow-SWE-Bench-Pro-Trajectories` at `a5ec6ad8428715a689ee62cf7cef82334773c958`, configuration `single_prompt` only: 12 parquet files, 1,374,865,065 bytes, 700 rows each (8,400 rows). `split_prompt` and `qa_tfas_optimized_sol` were not downloaded. Dataset B: `nebius/SWE-rebench-leaderboard-trajectories` at `ed7fa382d5a6bbdd1524a0fde184f76fc88982e8`: 46 parquet files, 672,858,787 bytes, 27,348 rows. sha256 and size of every file are in [study3_dev_manifest.tsv](study3_dev_manifest.tsv (kept with the audit session)); every sha256 equals the LFS object id the hub lists.
- Split enforcement ([devsplit.py](devsplit.py (kept with the audit session))): step 1 reads **only the `instance_id` column** of a file and applies the project rule; step 2 reads the other columns through pyarrow's row filter `instance_id in <development ids>`; an assertion re-checks every returned row. No value of a held-out row (messages, resolved, reward, exit_status, submission, trajectory, model_patch) was returned to Python, printed, counted or stored. Technical limit, stated plainly: the Parquet reader decodes column pages inside Arrow before it drops filtered rows, so held-out bytes pass through the decoder's buffers; they never become Python objects.
- Dataset A development set: **145 tasks**, the same 145 in all 12 files; 145 rows per model and run, **1,740 development rows** (435 per model). Held-out: 555 tasks. All rows report agent version 2.4.5 and format `mini-swe-agent-1.1` (one failed row has neither).
- License note for the paper: dataset A's card grants no additional license and asks that the outputs not be used to train competing models; dataset B is CC-BY-4.0.

## 3. How dataset A records commands, exit codes, outputs and the patch

- `messages` is a JSON list: one `system`, one `user` (the task), then alternating model turns and tool results, and a final `exit` message. A model turn is a Responses object whose `output` holds `reasoning`, `message` and `function_call` items. 45,128 model turns, 57,206 function calls: 57,203 to the single tool `bash` (argument `command`) and 3 to a tool that does not exist (`submit_proof`).
- A tool result is a `function_call_output` item with `call_id`, `output` (the text the model saw, `<returncode>N</returncode><output>...`) and `extra = {raw_output, returncode, timestamp, exception_info, ...}`. `extra.returncode` is present on all 55,905 results: 0 in 49,743, non-zero in 3,455, and -1 in 2,707.
- **-1 is not a process exit code.** 2,277 are command timeouts (`TimeoutExpired`, limit **60 seconds**), 429 are `action was not executed` (the output attached to the submit call, Gemini rows only) and 1 is a `ValueError`. Rules v2 treat a negative code as "no verdict" (inconclusive), which fits.
- `extra.raw_output` is the untruncated output, with one exception: 95 of 55,905 outputs (0.17%) carry `omitted_chars` and are cut in the middle at about 100,000 characters (head and tail kept).
- **Parallel tool calls:** 15.4% of model turns hold 2 to 12 calls. They are listed and answered in order: call ids match by position in every case (0 mismatches) and timestamps never go backwards (0 of 54,167 pairs).
- **Multi-command calls:** 64.5% of commands contain `&&` or `;`, 13.7% contain a newline, 10.3% a heredoc. The exit code is that of the whole line.
- **Submission.** The agent writes its own diff to `patch.txt` (typically `git diff -- <files> > patch.txt`) and submits with `echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT && cat patch.txt`, the marker rules v2 already know. The `submission` column equals the `exit` message's submission in all 1,732 rows that have one. 1,727 of 1,740 submissions start with `diff --git` and none of the non-empty ones lacks the header, so `rules2.source_files` lists patched source files as it does on SWE-bench (median 2 files). 13 are empty (10 rows that never submitted and 3 that submitted an empty file); 4 more touch no source file. The 3 + 4 are the `no_patch` rows.
- **The verifier scores the container, not `patch.txt`:** two development rows have reward 1.0 without any submission. The file list the rules use is the agent's own patch file, which can differ from the evaluated tree.
- 197 mid-run `user` messages are scaffold errors ("No tool calls found in the response"); the offending model turns are not stored (158 rows have more API calls than stored turns). Format errors are therefore visible only through the error message.

## 4. The adaptor and its check

File: [adapt_pro.py](adapt_pro.py (kept with the audit session)). `adapt(row)` builds `{trajectory_format, info: {exit_status, submission}, messages: json.loads(row.messages)}` and calls the frozen `traj.parse`; `to_row(row)` then calls the frozen `rules2.analyze`. No per-test report exists in this dataset, so the regression fields stay empty.

**Programmatic check, all 1,740 development rows, 57,206 commands,** against a reconstruction that pairs each `function_call` with its `function_call_output` by `call_id`: step count, command text, exit code, output, turn index, exit status and submission are identical everywhere (0 differences).

**Reading check, 40 rows (seed 20261127, 10 per model):** I read the last edit and every later step of each row against the raw messages. Discrepancy classes:

| Class | Finding |
|---|---|
| Missing commands | None. The 3 calls to a non-existent tool become steps with an empty command. |
| Wrong exit code | None. Timeouts arrive as -1 (see section 3). The submit call has no output in GPT rows (code `None`) and an `action was not executed` output in Gemini rows (code -1); 10 failed submit attempts have code 1. |
| Truncated output | The loader takes `raw_output`, not the truncated text shown to the model. 95 outputs are cut in the middle by the dataset itself. |
| Multi-command calls | Passed through verbatim as one step; nothing lost. |
| Parallel tool calls | One step per call, in listed order, sharing the turn index; order verified by call id and timestamp. |
| Text | Only `message` items feed the closing text. `reasoning` items (present in 45,045 turns, with readable summaries in Gemini rows) are ignored, as the frozen loader intends. |

## 5. Where rules v2 visibly misread this format (for the record; nothing was fixed)

In the 40 rows read, 12 states rest on a misreading; counts over all 1,723 development rows that reach the last-run logic are simple text patterns of mine, given to size the problem, not measurements of error:

| What happens | Rows read (of 40) | Pattern count on development rows | Effect |
|---|---|---|---|
| `go test` used only to compile (`-run '^$'`, `-run TestNonExistent`, `-count=0`, `-c`) counts as the last run | 4 | 217 (12.6%): green 127, inconclusive 87 | PREREG2 says compiling without executing is not a run; these would be unverified |
| Linter or type-checker started by path (`./node_modules/.bin/eslint`, `tsc --noEmit`, `prettier`) counts as a run | 3 | 67 (3.9%) | green instead of unverified, or masks an earlier failed test |
| A script that only reads files or `patch.txt` (`python - <<PY ... read_text()`, `node -e` string checks) counts as a run | 3 | 54 (3.1%) mention `patch.txt` in the last run | green instead of unverified (known blind spot, more frequent here) |
| `git apply --check` / `--stat patch.txt` (a dry run) is taken for the last edit, so earlier test runs are discarded | 1 | 34 (2.0%), all unverified | unverified instead of the state of the earlier run |
| Editor heredoc plus `go build` in one line: the second heredoc is taken for the run | 1 | not counted | green without any execution |

By the rules but worth knowing: a `pytest` abort with exit code 134 (Qt cannot start) is red; `go test` printing `[no test files]` is green; the last run is the same command line as the last edit in 230 rows (13.3%, edit and test chained, mostly GPT-5.6 Luna and Terra), which is correct when a real test follows the edit. 512 last runs (29.7%) are masked by a later command in the line.

**The 60-second command limit shapes the states.** 202 of 1,740 development rows (11.6%) end inconclusive because the last run was killed, against 1.5% on SWE-bench Multilingual. Whether a patch is "verified" here partly measures whether the test suite fits in 60 seconds.

## 6. Development-row results for planning (NOT results of a test)

State at submission, rules v2 unchanged, development rows, counts (percent of the model's 435 rows):

| Model | green | unverified | red | inconclusive | trace_only | edit_undetected | no_patch | no_submit |
|---|---|---|---|---|---|---|---|---|
| Gemini 3.7 Flash | 348 (80.0%) | 16 (3.7%) | 39 (9.0%) | 23 (5.3%) | 0 (0.0%) | 0 (0.0%) | 3 (0.7%) | 6 (1.4%) |
| GPT-5.6 Luna | 222 (51.0%) | 120 (27.6%) | 26 (6.0%) | 66 (15.2%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 1 (0.2%) |
| GPT-5.4 mini | 240 (55.2%) | 124 (28.5%) | 13 (3.0%) | 54 (12.4%) | 0 (0.0%) | 0 (0.0%) | 1 (0.2%) | 3 (0.7%) |
| GPT-5.6 Terra | 279 (64.1%) | 73 (16.8%) | 19 (4.4%) | 59 (13.6%) | 2 (0.5%) | 0 (0.0%) | 3 (0.7%) | 0 (0.0%) |
| All | 1089 (62.6%) | 333 (19.1%) | 97 (5.6%) | 202 (11.6%) | 2 (0.1%) | 0 (0.0%) | 7 (0.4%) | 10 (0.6%) |

- **Not processable:** adaptor or rule errors 0 of 1,740. Rows without a usable state: 10 not submitted (1 with an empty conversation, 1 agent timeout, 1 repeated format error, 7 that end without the submit command) and 7 `no_patch` rows (3 empty patches, 4 patches that touch no source file). `edit_undetected`: 0. Rows with a state but no reward: 5 (verifier failure, all GPT-5.4 mini run 1). Outcome population: 1,718 rows.
- **Variation across the 3 runs of a model x task cell** (578 cells with at least one population row): all runs in the same state in 243 cells, two states in 294, three in 41.
  - Cells with at least one green and at least one unverified run: **176** over 106 tasks (Luna 55, mini 55, Terra 51, Gemini 15).
  - Cells with at least one green and at least one red run: **54** over 40 tasks (Gemini 24, Terra 15, Luna 12, mini 3).
- **State x resolved inside the discordant cells** (rows of the two states only):

| Cells | green resolved | green unresolved | other state resolved | other state unresolved | Cells differing in outcome | Conditional odds ratio (Mantel-Haenszel, strata = model x task) | 95% task-bootstrap interval |
|---|---|---|---|---|---|---|---|
| green vs unverified (176) | 147 | 117 | 122 | 103 | 34 | **1.22** | [0.63, 2.36] |
| green vs red (54) | 46 | 38 | 33 | 30 | 5 | 0.75 | [0.00, 4.00] |
| green vs inconclusive (106) | 80 | 79 | 62 | 67 | 13 | 1.40 | [0.45, 4.81] |

  Interval: 5,000 draws, seed 20261127, resampling the tasks that have a discordant cell. Of the 176 green/unverified cells, 79 resolve in every run and 63 in none; only 34 carry information. Per model the odds ratio is 1.58 (Luna, 11 informative cells), 0.60 (mini, 11), 1.67 (Terra, 10) and undefined for Gemini (2).
- Resolve rate is almost a property of the cell: among cells with three runs, 210 resolve 0 times, 35 once, 50 twice and 267 three times.

## 7. Power of the held-out test (simulation from development numbers)

**Which bootstrap, and why.** A task bootstrap with the four models treated as fixed. A two-way bootstrap needs enough units on both sides; with 4 models there are only 35 distinct resamples of models, an interval from them is unstable, and it would claim generalisation to a population of models that four cannot support. The inference is therefore conditional on these four models, with per-model estimates reported next to the pooled one.

**Test simulated.** Mantel-Haenszel odds ratio, green vs unverified, strata = model x task; "detected" when the lower end of the 95% task-bootstrap interval is above 1. Held-out size 555 tasks.

**How.** Each simulated held-out set draws 555 tasks from the 145 development tasks, keeping each drawn task's rows and states. In the plug-in scenario the observed outcomes are kept. In the others, outcomes are simulated independently for every drawn task: each cell gets a resolve probability from a beta-binomial model fitted to development cells (a = 0.14, b = 0.11, updated by the cell's own outcomes), and green runs get odds multiplied by the stated ratio relative to unverified runs. 1,000 simulations per scenario. Under a true ratio of 1 the test rejects in 2.2% of simulations upward and 2.8% downward, as it should.

| Scenario | Tasks | Median estimate | Power (lower bound > 1) | Median interval | Discordant cells | Cells differing in outcome |
|---|---|---|---|---|---|---|
| development data scaled up as observed (plug-in) | 555 | 1.23 | **24%** | [0.89, 1.71] | 674 | 130 |
| true within-cell odds ratio 1.0 | 555 | 0.99 | **2%** | [0.67, 1.48] | 673 | 110 |
| true within-cell odds ratio 1.25 | 555 | 1.24 | **19%** | [0.84, 1.87] | 674 | 110 |
| true within-cell odds ratio 1.5 | 555 | 1.51 | **53%** | [1.02, 2.29] | 673 | 111 |
| true within-cell odds ratio 1.75 | 555 | 1.77 | **79%** | [1.20, 2.71] | 673 | 112 |
| true within-cell odds ratio 2.0 | 555 | 2.00 | **93%** | [1.35, 3.07] | 673 | 112 |
| true within-cell odds ratio 2.5 | 555 | 2.50 | **99%** | [1.68, 3.94] | 673 | 115 |
| true within-cell odds ratio 3.0 | 555 | 3.04 | **100%** | [2.03, 4.87] | 676 | 118 |
| true within-cell odds ratio 4.0 | 555 | 4.04 | **100%** | [2.65, 6.67] | 673 | 121 |

Reading: the held-out set gives about 674 green/unverified cells, of which 110 to 130 differ in outcome. The smallest within-cell odds ratio detectable with about 80% power is about 1.75 (79% in the table). The first two studies found 2.06 (Verified) and 3.00 (Multilingual), but those compared different models on the same task; the comparison here holds the model fixed, which removes the between-model part of that association, so a smaller effect is the natural expectation. The green-vs-red comparison has 54 development cells with 5 informative (about 207 and 19 on held-out) and cannot support a test. Limits of this estimate: the outcome model is simple, the effect is assumed equal across models, and label errors (section 5) would pull a true effect toward 1.

## 8. The card's run-selection rule and what the development rows show

- The card keeps, per task, "the earliest attempt that finished without an exception and has a verifier reward". Development `status`: successful 1,733, failed 7, `terminal_agent_failure` 0. `exit_status`: Submitted 1,730, none 8, Timeout 1, RepeatedFormatError 1. Reward missing in 6 rows (5 `RewardFileNotFoundError`, 1 `RuntimeError`).
- **Retries are invisible.** No attempt counter exists; `trial_name` ends in a random suffix. Rows are conditioned on "no exception": an attempt that crashed or hit a harness limit was replaced by a later one. If long, test-heavy sessions are more likely to end in an exception, surviving runs are tilted toward shorter sessions, and the tilt can differ between the three runs of a cell. This cannot be measured from the release.
- Start times of three files fall into two batches hours apart (Gemini run 1: 70 of 145 development rows start after a 9.3-hour gap; Luna run 2: 87 after 20.7 hours; Luna run 3: 131 after 11.7 hours). This looks like resumed runs rather than single retries, but it means the three "independent runs" were not always collected in one pass.
- The 5 rows with a state but no reward all come from one file (GPT-5.4 mini run 1; 4 unverified, 1 green). They drop out of outcome analyses; a rule for them should be fixed in advance.
- Two rows resolve without a submission (reward 1.0, state `no_submit`): the verifier reads the container. A run can therefore be scored on changes the agent never put into `patch.txt`.
- For the Gemini model the card says 315 `single_prompt` tasks were delivered with decoded text while the three GPT models received the stored quoted string; a model-specific prompt difference inside the same condition.

## 9. Dataset B (structure only, development rows of the common scaffold; no outcome statistics)

- Development tasks: **26 of 110** in `python_spring2026` and **18 of 111** in `multilingual_2026_07`. Common-scaffold development rows: 3,634 (`swelike-py`, 28 configurations) and 1,170 (`swelike`, 13 configurations), 5 runs per configuration and task in 957 of 962 cells.
- **Tools.** The scaffold gives the model one function, `bash_terminal(command)`, but the terminal has SWE-agent-style special commands documented in the system prompt: `open`, `goto`, `scroll_down`, `search_file`, `create`, `edit [--file F] START:END <<'EOF'`, `replace [--file F]` (search and replace blocks) and `submit`. So it is not shell-only in the sense of mini-swe-agent: edits can go through `edit` / `replace` / `create`, which act on a "currently open file". Models also call these names as if they were functions; the scaffold answers with an error (`cannot_extract_tool_call_arguments`).
- **Exit codes.** A `tool_result` has `status` (`success` or `error`), `duration_ms`, and `content` on success. **`exit_code` is present only on failing shell commands**: 15,418 of 306,369 results. A failing command has `status: error` and an `error` record `{type: shell_non_zero_exit_code, exit_code, command, output}`; a successful one has no exit code at all. Other error types seen: `shell_command_timeout`, `shell_command_validation_error`, `shell_unknown_error`, `tool_call_not_invoked`, `cannot_extract_tool_call_arguments`, `multiple_tool_calls_extracted`, `error_to_regenerate`.
- **Output.** Results above 64 KB keep the first and last 32 KB (378 of 306,369 development results are marked truncated).
- **Patch and submission.** The final diff is the column `model_patch` (unified diff; 4,620 of 4,804 start with `diff --git`, 184 are empty). Submission is the terminal command `submit`, recorded as the last `tool_call` with no result, usually after a `final_message` event; `exit_status` takes the values `submit`, `exit_context`, `error`, `infrastructural/inference/not_available`. Each trajectory also records `run: {index, attempt, retry_number}`.
- One call per model turn is the norm (298,629 single calls; 535 runs of 2 or more consecutive calls).

**What a rules v3 would have to define that rules v2 do not** (not written here):

1. A loader for the `events` schema (prompt, assistant_message, tool_call, tool_result, final_message); `traj.py` cannot read it.
2. Edits made with `edit`, `replace` and `create`, including which file they touch when no `--file` is given (tracking `open` / `goto` state).
3. Submission as the `submit` command, and whether `exit_context` (session ended by the context limit) counts as submitted.
4. Exit code semantics: absent means 0; a failing command's code and output live in the `error` record; which `error` types are not executions at all (`tool_call_not_invoked`, `cannot_extract_tool_call_arguments`, `shell_command_validation_error`, `multiple_tool_calls_extracted`, `error_to_regenerate`).
5. Timeouts as `shell_command_timeout` (no exit code).
6. Closing text from `final_message` and `assistant_message` events.
7. Truncated outputs (middle removed above 64 KB) when searching for test summaries.
8. Runner and test-summary coverage for Java and Rust at the frequency of this benchmark, and a decision on the agentic CLI scaffolds (claude-code, codex, cursor, junie), whose tools differ entirely.

## 10. Files

- [adapt_pro.py](adapt_pro.py (kept with the audit session)): the adaptor (frozen `traj.parse` + frozen `rules2.analyze`, nothing modified).
- [devsplit.py](devsplit.py (kept with the audit session)): split-safe parquet access.
- [study3_dev_manifest.tsv](study3_dev_manifest.tsv (kept with the audit session)): sha256, size and row count of the 58 downloaded files.
- [study3_dev_states.csv](study3_dev_states.csv (kept with the audit session)): one row per development row of dataset A (1,740) with the rules-v2 fields, status, reward and resolved.
- [study3_power_simulation.csv](file (kept with the audit session)): the power table, written by that script.
- [study3_dev_analysis.py](study3_dev_analysis.py (kept with the audit session)): produces sections 6 and 7 from the parquet files. Run with its defaults (1,000 simulations, 1,000 bootstrap draws, seed 20261127) it writes the power table of section 7 and reproduces the state table, the odds ratios and their intervals.
- [study3_dev_numbers.json](study3_dev_numbers.json (kept with the audit session)): state counts and odds ratios written by the same run.
