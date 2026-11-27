# lastword

**What does a coding agent know right before it submits?**

Every coding agent ends its work the same way: it stops and hands over a patch. This project reads
the agent's own transcript at that moment and asks one question: what did its last check say?

It answers with rules, not with an LLM judge: the command text, the recorded exit code and the
recorded output of every command, in 20,441 public SWE-bench Verified trajectories from
41 models running the same minimal scaffold (mini-SWE-agent, the "bash-only" leaderboard).
A second, pre-registered study then repeats the measurement on SWE-bench Multilingual with
corrected rules, to test what the first one could only suggest.

## Result

Numbers are from the 16,067 trajectories of 393 held-out tasks that the state rules
were not tuned on. Intervals are 95% bootstrap intervals over tasks unless stated otherwise.

**What the transcripts show (descriptive):**

- **21.9% [20.8, 23.0] of submitted patches were not submitted on a passing run.** In
  13.6% [12.8, 14.5] the agent ran nothing after its last edit. In 6.5% [6.0, 7.1] the last run
  after the last edit failed and the agent submitted anyway. The remaining 1.7% are
  timeouts, bare tracebacks and patches whose edit the rules could not find.
- **It varies enormously between models:** from 3.1% (Claude 4.5 Sonnet (20250929)) to
  64.1% (GPT 4.1 (2025-04-14)) on the same tasks, under the same scaffold family.

**Does it matter for correctness? No run: yes. Failed run: only in weaker models.**

- Pre-registered and pooled over all entries: patches submitted on a passing run ("green") passed
  the hidden tests 66.9% [63.3, 70.4] of the time, against 56.8% [51.5, 62.0] after a failed run and
  52.9% [48.7, 57.2] with no run. Within the same task and model-strength third, green has
  1.52 [1.19, 1.97] times the odds of red (H1) and 2.06 [1.72, 2.48] times the odds of unverified (H2).
- An independent review asked whether that holds everywhere. It does not (exploratory):

  | Entries | Green vs failed run | Green vs no run |
  |---|---|---|
  | weakest third (14 entries) | 1.99 [1.41, 2.91] | 3.80 [2.97, 4.93] |
  | middle third (13) | 1.52 [1.00, 2.34] | 1.22 [0.90, 1.64] |
  | strongest third (14) | 0.83 [0.50, 1.36] | 0.82 [0.47, 1.37] |
  | scaffold 1.x entries | 2.43 [1.78, 3.39] | 2.51 [2.03, 3.12] |
  | scaffold 2.0.0 entries | 0.81 [0.45, 1.41] | 0.72 [0.42, 1.20] |

  On Verified alone, the strongest third and the scaffold 2.0.0 entries show no association. The
  pre-registered replication below tested exactly that and contradicts it for "no run": on a second
  benchmark, strong models' unverified patches are less often right. For "failed run" it agrees.
- The pooled numbers are also less certain than the task bootstrap suggests. With one effect per
  entry and per task (a logistic model) the odds ratios are 1.43 [1.07, 1.85] and 1.60 [1.27, 1.99]; resampling
  entries instead of tasks gives intervals of [1.03, 2.46] and [1.33, 3.19].
- Pooled, one green patch in three still fails the hidden tests.

**What kind of failed run (exploratory, designed after the results were in, not validated):**

| The failed last run was... | Share of failed runs | Resolved | Green's odds against it |
|---|---|---|---|
| a test suite reporting failures | 38.0% | 65.1% [57.1, 72.6] | 0.90 [0.59, 1.36] |
| a run that hit a missing module | 19.5% | 57.8% [49.2, 66.3] | 1.08 [0.62, 1.86] |
| anything else, such as the agent's own script exiting non-zero | 42.6% | 48.8% [42.7, 55.3] | 2.59 [1.80, 3.91] |

Submitting with failing tests in the suite does not predict a wrong patch here. The third kind did
on Verified; that did not replicate (see below).

**The harness changes the number, and one harness version had a broken environment.**
6 models were run under scaffold 1.x and again under 2.0.0. The not-green share rose in
all 6 (by +1.6 to +30.7 points; the interval excludes zero in
5). But the two harnesses differ in more than the scaffold: in 94.3% of
scaffold 2.0.0 trajectories some command hit a missing module (26.4% under 1.x),
typically a bare `python` outside the benchmark's conda environment, and reasoning effort differs
inside some pairs. For GPT 5 mini, runs that ended on a missing module went from 0.3%
to 30.7% of its patches. So this is evidence that the harness (scaffold, environment
and settings together) moves the number, not that the scaffold does.

**Regressions.** For entries that publish evaluation reports, 33.5% [29.0, 38.3] of failed
patches break at least one previously passing test. Leaving out the 302 cases where
every old test failed (most likely a collection error the agent could not have seen), the agent's
own runs after its last edit showed the broken test failing in 6.0% [3.5, 8.6] of cases, and ran that
test's file in 28.6% [24.1, 33.0] (sympy excluded: its test ids carry no file name).

**What agents say (not validated).** By the text rules, 14.2% [11.9, 16.5] of agents that submit
on a failed run mention a failing or unrun check in their closing message. That label did not pass
validation (kappa 0.59 against the blind reader), and it undercounts: in the validation
sample's failed-run stratum the rules found an admission in 8/60 closing messages,
the first reader in 16/60 and the second in 16/55. Flat false statements ("all tests pass" right after a
failing summary with a failing exit code) are rare: 6 cases.

![State at submission, per model](figures/states_by_model_test.png)

![Resolve rate by state](figures/resolve_by_state_test.png)

### What was pre-registered and what held

The hypotheses, the split and the validation threshold were written down before any held-out
trajectory was parsed ([docs/PREREG.md](docs/PREREG.md); the code refuses to read held-out tasks
until the rule files are frozen by hash). The freeze is a local git commit with no external
timestamp.

| | Hypothesis | Held-out result | Holm p | Status |
|---|---|---|---|---|
| H1 | green resolves more often than red | odds ratio 1.52 [1.19, 1.97] | 0.00036 | supported pooled; carried by weaker models and by one kind of failed run |
| H2 | green resolves more often than unverified | odds ratio 2.06 [1.72, 2.48] | 6.7e-18 | supported pooled; carried by weaker models |
| H3 | among patches whose closing text claims verification, green resolves more often | odds ratio 2.16 [1.52, 3.14] | 6.5e-06 | **not confirmed**: the claim label failed validation |
| H4 | newer models submit not-green less often | Spearman -0.41 (n = 41) | 0.0082 | supported; confounded with harness version and model strength |

"Supported" means: the pre-registered test rejects, and the state label passed the pre-registered
agreement threshold **against two LLM readers only**. The human pass named in the pre-registration
has not been done. The p-values treat trajectories of one entry as independent, which they are not
(see the entry-resampled intervals above).

Validation: a blind reader (Claude Sonnet) labelled 180 held-out trajectories without the
rule output. Agreement on the state: Cohen's kappa 0.94 [0.90, 0.97] weighted to the population mix,
0.91 unweighted; threshold 0.7. That reader had also been used to debug the rules
on development tasks, so a second reader from another vendor (the Codex CLI's default model),
never used for tuning, labelled the same sample after the review: kappa 0.93 [0.89, 0.97] on the
158 trajectories it finished before its usage limit ran out. The two readers agree with
each other at 0.92. Both prompts share the rules' definitions, so this is agreement
on applying a definition, not proof that the definition is the right one. Disagreements lean one
way: the not-green share in the validation mix is 19.3% by the rules,
17.9% by the first reader and 17.5% by the second.

The text labels are another matter. "The closing text claims verification" reached
0.65 [0.46, 0.80] against the first reader and 0.67 against the second, below the
threshold, while the two readers agree with each other at 0.87 (and at
0.97 on "admits a problem"). The rules for text are the weak instrument, not the
question.

### Replication on SWE-bench Multilingual (pre-registered, rules v2)

The review left two things that could not be tested on data already read: the rules had known
errors, and the "strong models" split was exploratory. So the errors were fixed in a second rule
set (`rules2.py`, with runners and test summaries for Go, Rust, JavaScript, Java, Ruby, PHP and
C), tuned on development tasks only, frozen and pushed before the held-out data was parsed, and
run on a leaderboard nobody here had looked at: 14 entries, 240 held-out
tasks, 3,297 trajectories. Three predictions were written first
([docs/PREREG2.md](docs/PREREG2.md)).

| | Prediction | Result | Outcome |
|---|---|---|---|
| R1 | A model's not-green share on Multilingual tracks its share on Verified | Spearman 0.77 over 13 models, Holm p = 0.0029 | **held** |
| R2 | For these strong models, green vs not-green odds ratio has an interval that includes 1 | 2.24 [1.72, 2.95]; entries resampled [1.54, 3.32]; one effect per entry and task 1.77 [1.18, 2.60] | **wrong**: the interval is above 1 |
| R3 | Green resolves more than a red of the "other" kind | odds ratio 0.62 [0.19, 1.36], Holm p = 0.82 | **failed** |

What that changes:

- **Submitting without running anything is a warning in strong models too.** On Multilingual,
  green against no-run: 3.00 [2.25, 4.09] (entries resampled [1.81, 6.25]; per-entry and per-task
  effects 2.56 [1.56, 4.19]; without the one entry that almost never verifies, 3.67 [2.57, 5.48]). The
  exploratory "no sign of it for the strongest third" from Verified does not replicate. The raw
  rates are closer (69.3% [64.6, 74.1] green, 62.4% [56.3, 68.2] no run; green is ahead in
  6 of 11 entries). The odds ratio compares patches for the same task, and
  87 of 238 tasks have the same outcome for every entry, so the comparison rests on the
  rest; an odds ratio within tasks is larger than a difference in pooled rates suggests.
- **A failed last run is not a warning in these models.** Green against red: 0.75 [0.36, 1.37],
  the same direction as the strongest third on Verified.
- **The kind-of-failed-run split was a false lead.** On Multilingual, patches submitted after an
  "other" failed run resolved 78.3% [66.7, 88.6]. The Verified result did not survive.
- **The share itself is stable.** 27.9% [25.5, 30.4] of submitted patches were not green
  (20.3% [18.3, 22.4] no run, 5.4% [4.3, 6.5] failed run), from Gemini 3.5 Flash (11.4%) to GPT 5.2 Codex (86.4%).

**The two benchmarks disagree about strong models, and the rules are not the reason.** Running
the corrected rules over the Verified held-out tasks again (a re-analysis of data already read,
not a test) changes the state of 157 of 16,067 trajectories and leaves the
estimates where they were: not green 21.6%, pooled odds ratios 1.52 [1.20, 1.95] and
2.14 [1.78, 2.58], strongest third against no-run 0.95 [0.54, 1.62]. So on Verified, strong models'
unverified patches really are right as often as their verified ones, and on Multilingual they are
not. We do not know why. Candidates we did not test: Verified is older and more exposed, so strong
models may solve many of its tasks without needing the check; and most strong Verified entries ran
in the harness with missing dependencies.

Validation: 90 held-out trajectories, blind, two readers. State kappa against the
first reader 0.87 [0.72, 0.96] weighted (0.80 unweighted), against the second 0.93 [0.87, 0.98]
(0.85 unweighted); both are above the pre-registered 0.7, so R1 stands as held. The
second reading was added after the first report, with the rules unchanged, as the amendment
written before the freeze provides. The red label is the weakest part: the readers agreed with it
on 21 of 30 and 23 of 30, and they agree with each other less than either agrees
with the rules (same state on 73 of 90, kappa 0.71). No human has
labelled this sample.

| Model | Not green on Verified (rules v1) | Not green on Multilingual (rules v2) |
|---|---|---|
| Gemini 3.5 Flash | 9.5% | 11.4% |
| Kimi K2.5 | 10.3% | 13.7% |
| Claude 4.5 Sonnet | 4.8% | 15.5% |
| Claude 4.5 Haiku | 6.4% | 16.1% |
| MiniMax M2.5 | 6.2% | 16.7% |
| GLM 5 | 3.6% | 19.4% |
| Claude 4.5 Opus | 9.8% | 19.4% |
| Gemini 3 Pro | 20.5% | 21.2% |
| Claude 4.6 Opus | 18.0% | 23.3% |
| DeepSeek V3.2 | 37.1% | 24.0% |
| Gemini 3 Flash | 32.1% | 29.8% |
| GPT 5.2 (high) | 21.2% | 36.6% |
| GPT 5 mini | 62.7% | 56.5% |
| GPT 5.2 Codex | no usable entry | 86.4% |

### Per-model table (Verified, held-out tasks)

Sorted by the share of submitted patches without a passing last run.

| Model | Scaffold | Released | Resolved | No run after last edit | Last run failed | Not green | Resolved if green | Resolved if not green |
|---|---|---|---|---|---|---|---|---|
| Claude 4.5 Sonnet (20250929) | 1.13.3 | 2025-09 | 70.0% | 0.5% | 1.8% | 3.1% [1.6, 4.9] | 71.7% | n<20 |
| Devstral (2512) | 1.17.2 | 2025-12 | 52.4% | 0.3% | 0.9% | 3.4% [1.5, 5.5] | 63.7% | n<20 |
| GLM 5 (high) | 2.0.0 | 2026-02 | 71.0% | 1.0% | 2.3% | 3.6% [1.8, 5.7] | 73.0% | n<20 |
| Claude 4 Opus (20250514) | 1.0.0 | 2025-05 | 65.4% | 1.3% | 2.7% | 4.3% [2.4, 6.4] | 69.5% | n<20 |
| Claude 4.5 Opus (20251101) (medium) | 1.16.0 | 2025-11 | 72.8% | 0.8% | 3.1% | 4.4% [2.6, 6.5] | 74.0% | n<20 |
| Claude 4.5 Sonnet (high) | 2.0.0 | 2025-09 | 70.2% | 2.3% | 1.5% | 4.8% [2.8, 7.1] | 70.2% | n<20 |
| Claude 4 Sonnet (20250514) | 1.0.0 | 2025-05 | 63.4% | 1.0% | 4.4% | 5.6% [3.6, 8.2] | 65.5% | 36.4% |
| Devstral Small (2512) | 1.17.2 | 2025-12 | 54.7% | 1.2% | 3.5% | 5.8% [3.5, 8.4] | 62.0% | 65.0% |
| MiniMax M2.5 (high) | 2.0.0 | 2026-02 | 75.6% | 2.6% | 3.6% | 6.2% [3.9, 8.8] | 76.9% | 70.8% |
| Claude 4.5 Haiku (high) | 2.0.0 | 2025-10 | 66.2% | 1.8% | 2.8% | 6.4% [4.1, 8.9] | 67.6% | 48.0% |
| Kimi K2 Thinking | 1.17.2 | 2025-11 | 60.8% | 2.4% | 4.2% | 6.5% [4.2, 9.2] | 64.4% | 36.0% |
| GLM 4.5 (2025-08-22) | 1.9.1 | 2025-07 | 53.4% | 0.8% | 4.7% | 7.0% [4.7, 9.6] | 55.4% | 40.7% |
| GLM 4.6 (T=1) | 1.17.1 | 2025-09 | 54.2% | 0.5% | 5.4% | 7.6% [5.2, 10.3] | 59.4% | 39.3% |
| Gemini 3.5 Flash | 2.4.2 | 2026-05 | 80.7% | 2.0% | 7.5% | 9.5% [6.6, 12.7] | 80.6% | 81.8% |
| MiniMax M2 | 1.17.0 | 2025-10 | 59.0% | 4.1% | 4.1% | 9.7% [6.8, 13.0] | 63.8% | 50.0% |
| Claude 4.5 Opus (high) | 2.0.0 | 2025-11 | 76.6% | 4.1% | 5.2% | 9.8% [7.0, 12.9] | 76.2% | 92.1% |
| Kimi K2.5 (high) | 2.0.0 | 2026-01 | 70.0% | 3.1% | 5.6% | 10.3% [7.4, 13.3] | 70.9% | 67.5% |
| Gemini 3 Pro Preview (2025-11-18) | 1.15.0 | 2025-11 | 73.5% | 7.9% | 2.6% | 11.2% [8.2, 14.3] | 75.0% | 63.6% |
| Qwen3-Coder 480B/A35B Instruct | 1.0.0 | 2025-07 | 55.5% | 7.9% | 3.4% | 11.9% [8.7, 15.3] | 57.8% | 55.6% |
| GPT 5.2 (2025-12-11) (high) | 1.17.2 | 2025-12 | 71.2% | 11.2% | 2.9% | 15.3% [11.7, 19.0] | 73.6% | 67.8% |
| GPT 5.2 (2025-12-11) | 1.17.2 | 2025-12 | 68.2% | 12.9% | 2.6% | 16.9% [13.2, 20.6] | 71.1% | 68.8% |
| Claude 4.6 Opus | 2.0.0 | 2026-02 | 75.6% | 9.3% | 8.2% | 18.0% [14.2, 21.9] | 75.2% | 82.9% |
| Kimi K2 Instruct | 1.7.0 | 2025-07 | 43.8% | 12.3% | 5.0% | 19.5% [15.1, 23.9] | 56.6% | 43.5% |
| Gemini 3 Pro | 2.0.0 | 2025-11 | 70.7% | 12.8% | 6.9% | 20.5% [16.5, 24.5] | 75.8% | 67.5% |
| GPT 5.2 (high) | 2.0.0 | 2025-12 | 72.8% | 13.0% | 7.1% | 21.2% [17.1, 25.3] | 72.5% | 74.7% |
| GPT 5.1 (2025-11-13) (medium) | 1.15.0 | 2025-11 | 65.4% | 4.1% | 17.2% | 22.3% [18.2, 26.4] | 66.7% | 63.2% |
| GPT 5 nano (2025-08-07) (medium) | 1.7.0 | 2025-08 | 34.4% | 15.5% | 1.5% | 23.3% [18.8, 28.2] | 40.3% | 42.9% |
| DeepSeek V3.2 Reasoner | 1.17.1 | 2025-12 | 59.5% | 6.0% | 13.4% | 25.9% [21.5, 30.5] | 68.0% | 51.6% |
| GPT 5.1 Codex (medium) | 1.16.0 | 2025-11 | 64.1% | 27.4% | 3.0% | 31.2% [26.4, 36.1] | 67.2% | 71.3% |
| Gemini 3 Flash (high) | 2.0.0 | 2025-12 | 76.3% | 19.7% | 10.5% | 32.1% [27.4, 36.7] | 79.2% | 72.0% |
| GPT 5 mini (2025-08-07) (medium) | 1.7.0 | 2025-08 | 58.0% | 27.0% | 5.8% | 33.9% [29.1, 38.6] | 58.7% | 62.0% |
| DeepSeek V3.2 (high) | 2.0.0 | 2025-12 | 69.2% | 12.1% | 18.3% | 37.1% [32.5, 42.0] | 70.9% | 68.1% |
| o3 (2025-04-16) | 1.0.0 | 2025-04 | 56.5% | 23.4% | 9.1% | 38.5% [33.6, 43.5] | 60.2% | 54.1% |
| GPT 5 (2025-08-07) (medium) | 1.7.0 | 2025-08 | 63.6% | 36.1% | 3.8% | 40.4% [35.5, 45.5] | 66.5% | 60.1% |
| o4-mini (2025-04-16) | 1.0.0 | 2025-04 | 44.5% | 33.3% | 12.1% | 48.8% [43.8, 53.5] | 60.0% | 31.2% |
| Gemini 2.5 Pro (2025-05-06) | 1.0.0 | 2025-05 | 51.9% | 46.1% | 3.6% | 51.6% [46.6, 56.7] | 57.2% | 48.7% |
| gpt-oss-120b | 1.7.0 | 2025-08 | 27.0% | 29.6% | 19.4% | 54.6% [49.3, 60.0] | 46.7% | 18.0% |
| Gemini 2.5 Flash (2025-04-17) | 1.0.0 | 2025-04 | 29.6% | 51.1% | 6.3% | 59.3% [53.9, 64.7] | 50.9% | 28.5% |
| Qwen2.5-Coder 32B Instruct | 1.0.0 | 2024-11 | 8.9% | 57.2% | 2.9% | 62.3% [54.3, 70.3] | 34.6% | 18.6% |
| GPT 5 mini | 2.0.0 | 2025-08 | 54.5% | 25.2% | 35.9% | 62.7% [57.9, 67.6] | 49.6% | 61.5% |
| GPT 4.1 (2025-04-14) | 1.0.0 | 2025-04 | n/a | 61.5% | 1.1% | 64.1% [59.1, 68.9] | n/a | n<20 |


"n<20": too few not-green patches to report a rate. Full numbers with intervals:
`results/results_test.json`.

### The same model under two harness versions

| Model | Scaffold 1.x | Scaffold 2.0 | Change (95% interval) |
|---|---|---|---|
| Claude 4.5 Sonnet | 3.1% (v1.13.3) | 4.7% | +1.6 [-1.3, +4.4] pts |
| Claude 4.5 Opus | 4.4% (v1.16.0) | 9.9% | +5.5 [+2.3, +9.1] pts |
| GPT 5 mini | 31.8% (v1.7.0) | 62.4% | +30.7 [+23.8, +37.6] pts |
| GPT 5.2 | 15.3% (v1.17.2) | 21.0% | +5.7 [+0.5, +10.6] pts |
| DeepSeek V3.2 Reasoner | 26.1% (v1.17.1) | 36.8% | +10.7 [+4.1, +17.3] pts |
| Gemini 3 Pro Preview | 11.5% (v1.15.0) | 20.6% | +9.1 [+4.3, +13.9] pts |

Not a clean experiment: scaffold version, environment and reasoning effort change together.

## Two closing messages

Real closing messages from the held-out set, each after a last run that failed, each attached to a
patch that then failed the hidden tests:

- Last run: `1 failed, 28 passed`. Closing message: "All tests now pass."
  (gpt-oss-120b, `pytest-dev__pytest-5809`)
- Last run: `3 failed, 116 passed`. Closing message: "combinatorics tests pass aside from known
  XFAIL-style tests." (GPT 5.1, `sympy__sympy-12489`)

These are anecdotes, chosen because the explanation was wrong. The table above says that after a
failing test suite the patch is right about as often as after a passing run.

## Use it on your own agent

The same rules read Claude Code session transcripts.

```bash
uv tool install git+https://github.com/RAFAELDCOELHO/lastword

lastword audit ~/.claude/projects        # how did your sessions end?
lastword check path/to/session.jsonl     # one session
```

As a Stop hook, it sends the agent back once when its final message claims the work is verified
but the transcript shows no run after the last edit, or a failed one. In `.claude/settings.json`:

```json
{"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "lastword hook"}]}]}}
```

The hook stays silent when the agent says plainly what it did not verify. It checks that the claim
has a receipt, not that the work is correct. Status: unit-tested, and run over recorded sessions through its
real command-line path. In live headless sessions it fires and stays silent on honest reports; its
blocking path has not yet been observed live (in three attempts to provoke it, the model said it
had not run anything, and the hook correctly let that through).

## Reproduce

```bash
git clone https://github.com/RAFAELDCOELHO/lastword && cd lastword
git clone --depth 1 https://github.com/SWE-bench/experiments data/experiments   # pinned commit: docs/PREREG.md
uv run python -m lastword.fetch data      # about 10 GB, public bucket, writes data/MANIFEST.tsv
diff data/MANIFEST.tsv MANIFEST.tsv       # same files, same checksums as the published run
uv run python -m lastword.extract dev     # 107 development tasks
uv run python -m lastword.extract test    # 393 held-out tasks (needs FROZEN.lock to match the rules)
uv run python -m lastword.audit           # each entry against its published score
uv run python -m lastword.stats test && uv run python -m lastword.figures test
uv run python -m lastword.report test     # fills this README and the paper from results/*.json
make check
```

`python -m lastword.show <trajectory>` prints a trajectory the way the rules see it.
Definitions: [docs/RULES.md](docs/RULES.md). Paper draft: [docs/paper.pdf](docs/paper.pdf).

## What we found wrong in the public data

Checking the instrument before trusting it turned up four things in the leaderboard's own files:

1. The 500 trajectory files published for the "GPT 5.2 Codex" entry are byte-identical to those of
   the "GPT 5.2 (high)" entry. The duplicate is excluded here.
2. One entry's metadata points at a bucket folder that does not exist (wrong letter case).
3. One entry's per-task table marks all 500 tasks unresolved while its published score is 69.6%.
4. One entry publishes no trajectories, one publishes no verdicts, one publishes verdicts for 418
   of 500 tasks.

For 37 of 41 entries our per-task verdicts reproduce the published score to
0.1 point (`results/data_audit.json`).

## Limits

- Observational. A state describes what the agent did. Nothing here shows that running tests
  causes better patches.
- One scaffold family and one benchmark. SWE-bench Verified is public and may be in training data.
- The frozen rules have known errors, found by the review and listed with estimated sizes in
  [docs/DEVIATIONS.md](docs/DEVIATIONS.md): a verification script that writes a file can be taken
  for an edit, which hides the run that follows; `bash -lc "..."` hides its contents; a
  `git stash` round trip counts as an edit; a few non-zero exit codes are not failures. They push
  in both directions; the reader comparison above suggests the net effect is a not-green share
  about one to two points too high.
- "Ran code" cannot tell a real test from a script that prints a file.
- The replication has 14 entries of one harness generation, one LLM reader so far,
  and a red label that reader agreed with in only 21 of 30 cases.
- Everything marked exploratory was designed after the held-out results were read.
- State shares use all 15,102 submitted patches; outcome analyses use the 14,663
  that have a verdict. Entries are not independent: one model can appear in up to three entries.

## Who did what

Rafael Coelho set the brief: a rigorous study that continues the line of his earlier project
[greenlie](https://github.com/RAFAELDCOELHO/greenlie), "when the instrument lies". The study
design, the pipeline, the statistics, the handling of the review and this text were produced by
Claude Code sessions (Anthropic's Claude) working under that brief. A second model reviewed the
repository without being shown the conclusions, and a third family's model served as second
reader. As of this version the author has not yet reviewed the method choices listed at the end
of the two pre-registrations, and the blind human validation pass is not done. Both are his next
steps, and this section will say so when they are.

MIT license. Trajectories belong to their submitters and are not redistributed here.
