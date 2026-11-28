# lastword

**What did a coding agent's last run show when it submitted?**

Every coding agent ends its work the same way: it stops and hands over a patch. This project reads
the agent's own transcript at that moment and asks one question: what did the last program it ran
after its last edit show?

It answers with rules, not with an LLM judge: the command text, the recorded exit code and the
recorded output of every command, in 20,441 public SWE-bench Verified trajectories from
41 leaderboard entries (34 distinct models) running the same minimal
scaffold (mini-SWE-agent, the "bash-only" leaderboard). A second study then repeats the
measurement on SWE-bench Multilingual with corrected rules and predictions written in advance.

**The blind human pass failed.** On 27 November 2026 the human check of the state label that the
pre-registration names was scored. It was run in a reduced design, fixed in an amendment written
after all results were known and before any human label existed
([docs/AMENDMENT_HUMAN.md](docs/AMENDMENT_HUMAN.md)): one rater (the author), 30 held-out
trajectories instead of 60, state only, 30 to 60 minutes by his own account. Cohen's kappa against
the rules: 0.25 [0.00, 0.55] (unweighted 0.24; same state on 16 of 30), below the
pre-registered 0.7. **By the rule fixed in advance, H1, H2 and H4 are reported as not confirmed.**
The rater also disagrees with both LLM readers (kappa 0.17 and 0.31 (n = 26)) and named
the same last-edit step as the rules in 1 of 30 items. One rater at one to two minutes
per transcript cannot settle which side is right. Two post-hoc machine readings of the
14 disagreements exist; neither is an independent adjudication and neither can change
this verdict ([docs/DEVIATIONS.md](docs/DEVIATIONS.md)). Every number below that depends on the
state label, the shares included, is a measurement with an instrument that one blind human rater
did not reproduce. There is no second human pass in this version; a second, external rater
remains open.

**Reported separately; none of it offsets that failure.** The numbers reproduce: an independent
audit recomputed them with code written from the documents. The state label agrees with two LLM
readers (kappa 0.93 to 0.94) that are prompted with the rules' own written definition: that is
agreement on applying a definition, not a substitute for the human check. As measured with that
label, the pooled no-run estimate on Verified (H2) stays above 1 under each resampling scheme and
model we tried; it does not in the middle and strongest thirds of entries, nor on Verified for the
13 models compared like for like with Multilingual. The failed-run estimate (H1) does not
survive resampling the models. Measuring validation after the last edit with rules is not new (see
[Related work](#related-work)); what this repository adds is listed there.

## Result

Numbers are from the 16,067 trajectories of 393 held-out tasks that the state rules
were not tuned on. Intervals are 95% bootstrap intervals over tasks unless stated otherwise. All
of them use the rules' state label, which failed the blind human pass (above).

**What the transcripts show (descriptive):**

- **For 21.9% [20.8, 23.0] of submitted patches, the last program the agent ran after its last
  edit failed or did not exist.** In 13.6% [12.8, 14.5] the agent ran nothing after its last
  edit. In 6.5% [6.0, 7.1] the last run failed and the agent submitted anyway. The remaining
  1.7% are timeouts, bare tracebacks and patches whose edit the rules could not find.
- **It varies enormously between entries:** from 3.1% (Claude 4.5 Sonnet (20250929)) to
  64.1% (GPT 4.1 (2025-04-14)) on the same tasks, under the same scaffold family.
- **"Green" is not "tests passed".** Green means only that the last run did not visibly fail.
  Reading those runs again: 25.9% end on a test summary with no failures,
  70.3% on some other program that exited 0, and 3.8% on a run whose exit code
  was masked and that printed no summary (rules v1; under the corrected rules 27.0%,
  69.2%, 3.8%; on Multilingual, rules v2: 41.1%, 41.9%,
  17.0%).

**State and correctness, as measured with a label that failed its human check. No run: a pooled
association, concentrated in weaker entries. Failed run: not robust.**

- Pre-registered and pooled over all entries: green patches passed the hidden tests
  66.9% [63.3, 70.4] of the time, against 52.9% [48.7, 57.2] with no run and
  56.8% [51.5, 62.0] after a failed run. Within the same task and model-strength third, green has
  2.06 [1.72, 2.48] times the odds of unverified (H2) and 1.52 [1.19, 1.97] times the odds of red (H1).
- Those intervals resample tasks only. Every entry attempts every task, so the same models repeat.
  Resampling models together with tasks (added after the audit, not pre-registered;
  5,000 draws; the second decimal of these intervals is not stable across seeds, and
  by the audit's check their upper ends can move in the first):
  H2 [1.23, 3.54], H1 [0.86, 3.08]. H1's interval includes 1; with vendors instead of models as the
  resampled clusters it is [0.998, 2.76]. Which clustering to prefer was not fixed in advance.
  As differences in the share resolved: H2 +8.0 [+2.1, +14.8] points, H1 +4.1 [-1.4, +10.6] points.
- The no-run association is concentrated in weaker entries (exploratory):

  | Entries | Green vs failed run | Green vs no run |
  |---|---|---|
  | weakest third (14 entries) | 1.99 [1.41, 2.91] | 3.80 [2.97, 4.93] |
  | middle third (13) | 1.52 [1.00, 2.34] | 1.22 [0.90, 1.64] |
  | strongest third (14) | 0.83 [0.50, 1.36] | 0.82 [0.47, 1.37] |
  | scaffold 1.x entries | 2.43 [1.78, 3.39] | 2.51 [2.03, 3.12] |
  | scaffold 2.0.0 entries | 0.81 [0.45, 1.41] | 0.72 [0.42, 1.20] |

  Strength and harness generation are nearly collinear (9 of the strongest third's
  entries ran scaffold 2.0.0; 13 of the weakest third's ran 1.x). We also detect no
  association among the stronger entries that ran the older harness: for the 15 entries of
  the upper two thirds under scaffold 1.x (11 of them from the middle third), green
  against no run is 1.05 [0.62, 1.79] (this interval resamples tasks and models; those in the table
  resample tasks only). One entry of the weakest third publishes no verdicts and does not
  enter any odds ratio.
- Pooled, one green patch in three still fails the hidden tests.

Every odds ratio with the checks next to it (the last three columns were added after the audit):

| Contrast | Odds ratio [tasks resampled] | [tasks and models resampled] | Risk difference, points [tasks and models resampled] | Conditional logit with entry effects [Wald] |
|---|---|---|---|---|
| Verified, green vs failed run (H1) | 1.52 [1.19, 1.97] | [0.86, 3.08] | +4.1 [-1.4, +10.6] | 1.40 [1.10, 1.78] |
| Verified, green vs no run (H2) | 2.06 [1.72, 2.48] | [1.23, 3.54] | +8.0 [+2.1, +14.8] | 1.56 [1.29, 1.89] |
| Verified, weakest third, green vs failed run | 1.99 [1.41, 2.91] | [0.90, 8.52] | +8.8 [-1.4, +25.6] | not fitted |
| Verified, weakest third, green vs no run | 3.80 [2.97, 4.93] | [1.77, 11.06] | +18.2 [+7.3, +30.1] | not fitted |
| Verified, middle third, green vs failed run | 1.52 [1.00, 2.34] | [0.74, 4.05] | +4.0 [-2.7, +11.8] | not fitted |
| Verified, middle third, green vs no run | 1.22 [0.90, 1.64] | [0.72, 2.01] | +1.9 [-2.9, +6.8] | not fitted |
| Verified, strongest third, green vs failed run | 0.83 [0.50, 1.36] | [0.28, 2.01] | -1.2 [-7.9, +4.2] | not fitted |
| Verified, strongest third, green vs no run | 0.82 [0.47, 1.37] | [0.33, 1.84] | -1.4 [-7.0, +4.5] | not fitted |
| Multilingual, green vs not green (R2) | 2.24 [1.72, 2.95] | [1.30, 3.87] | +9.1 [+2.7, +16.7] | 1.68 [1.23, 2.30] |
| Multilingual, green vs no run | 3.00 [2.25, 4.09] | [1.55, 6.96] | +12.8 [+4.9, +24.1] | 2.32 [1.59, 3.40] |
| Multilingual, green vs failed run | 0.75 [0.36, 1.37] | [0.20, 2.26] | -2.5 [-12.6, +6.9] | 0.70 [0.36, 1.35] |

**What kind of failed run (exploratory, designed after the results were in, not validated):**

| The failed last run was... | Share of failed runs | Resolved | Green's odds against it |
|---|---|---|---|
| a test suite reporting failures | 38.0% | 65.1% [57.1, 72.6] | 0.90 [0.59, 1.36] |
| a run that hit a missing module | 19.5% | 57.8% [49.2, 66.3] | 1.08 [0.62, 1.86] |
| anything else, such as the agent's own script exiting non-zero | 42.6% | 48.8% [42.7, 55.3] | 2.59 [1.80, 3.91] |

On Verified the third kind carried H1. That did not replicate (see below).

**The same model under two harness versions.** 6 models were run under scaffold 1.x and again
under 2.0.0. The not-green share rose in all 6 (by +1.6 to +30.7
points; the interval excludes zero in 5). But the two harnesses differ in more than
the scaffold: under 2.0.0 almost every trajectory hit a missing module at least once
(94.3%, against 26.4% under 1.x), typically a bare `python` outside the
benchmark's conda environment, and reasoning effort differs inside some pairs. For GPT 5 mini,
runs that ended on a missing module went from 0.3% to 30.7% of its
patches. We did not measure how often a missing module prevented the agent from running tests, so
this comparison is not interpretable as an effect of the scaffold.

**Regressions.** For entries that publish evaluation reports, 33.5% [29.0, 38.3] of failed
patches break at least one previously passing test. Leaving out the 302 cases where
every old test failed (most likely a collection error the agent could not have seen), the agent's
own runs after its last edit showed the broken test failing in 6.0% [3.5, 8.6] of cases, and ran that
test's file in 28.6% [24.1, 33.0] (sympy excluded: its test ids carry no file name).

**What agents say (not validated).** By the text rules, 14.2% [11.9, 16.5] of agents that submit
on a failed run mention a failing or unrun check in their closing message. That label did not pass
validation (kappa 0.59 against the blind reader), and it undercounts: in the validation
sample's failed-run stratum the rules found an admission in 8/60 closing messages,
the first reader in 16/60 and the second in 16/55. In
10 trajectories the closing text says tests pass right after a failing summary with a
failing exit code; in 6 of them it also admits no problem anywhere. These are counts from
a label that failed validation: a lower bound, not a rate.

![State at submission, per entry](figures/states_by_model_test.png)

![Resolve rate by state](figures/resolve_by_state_test.png)

### What was pre-registered, and its status

The hypotheses, the split and the validation threshold were written down before any held-out
trajectory was parsed ([docs/PREREG.md](docs/PREREG.md); the code refuses to read held-out tasks
until the rule files are frozen by hash). The freeze is a local git commit made before the
held-out rows were extracted; for this first study it was pushed to a remote only after the
results existed, so nothing outside this machine timestamps it. The split is over tasks: every
entry is on both sides.

| | Hypothesis | Held-out result | Holm p (assumes independent trajectories) | Status |
|---|---|---|---|---|
| H1 | green resolves more often than red | odds ratio 1.52 [1.19, 1.97] | 0.00036 | **not confirmed**: the state label failed the blind human pass. As measured: the test rejects under task resampling; the interval includes 1 when models are resampled too |
| H2 | green resolves more often than unverified | odds ratio 2.06 [1.72, 2.48] | 6.7e-18 | **not confirmed**: the state label failed the blind human pass. As measured: the test rejects; the pooled interval also excludes 1 under two-way resampling; concentrated in weaker entries |
| H3 | among patches whose closing text claims verification, green resolves more often | odds ratio 2.16 [1.52, 3.14] | 6.5e-06 | **not confirmed**: the claim label failed validation |
| H4 | newer models submit not-green less often | Spearman -0.41 (n = 41) | 0.0082 | **not confirmed**: the state label failed the blind human pass. As measured: the test rejects; descriptive and confounded with harness version and model strength |

None of the four hypotheses is confirmed. The pre-registration requires the state label to reach
kappa 0.7 against a blind human reader; it reached 0.25 [0.00, 0.55]. Rules against the human rater,
30 items (rows: rules; columns: human unverified / red / green):

| Rules say | Human says: unverified / red / green |
|---|---|
| unverified | 3 / 2 / 6 |
| red | 1 / 2 / 3 |
| green | 1 / 1 / 11 |

(Items per rules' state: 11 / 6 / 13.)

The rater called 20 of the 30 green. Against the rules v2 the kappa is
0.22. One rater, who is the author, 30 items, a wide interval: this does not show that
the rules are wrong, and the agreement with two LLM readers does not show that they are right. A
second, external human rater remains open; this version has none.

H4 is also close to a re-measurement: the same entries had been seen on development tasks, and their
not-green shares on development and held-out tasks correlate at 0.96.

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

### A second study on SWE-bench Multilingual (rules v2, predictions written first)

The first study left two things that could not be tested on data already read: the rules had known
errors, and the split by model strength was exploratory. So the errors were fixed in a second rule
set (`rules2.py`, with runners and test summaries for Go, Rust, JavaScript, Java, Ruby, PHP and
C), tuned on development tasks only, frozen and pushed before the held-out data was parsed, and
run on a leaderboard nobody here had looked at: 14 entries, 238 held-out
tasks, 3,295 trajectories ([docs/PREREG2.md](docs/PREREG2.md)). The pre-registration calls
these entries strong. That is not accurate: of the 13 that are models with a Verified
entry, 10 sit in Verified's strongest third, 2 in the middle
(Claude 4.5 Haiku, Gemini 3 Pro) and 1 in the weakest (GPT 5 mini);
GPT 5.2 Codex has no usable Verified entry.

| | Prediction | Result | Outcome |
|---|---|---|---|
| R1 (tested) | A model's not-green share on Multilingual tracks its share on Verified | Spearman 0.77 over 13 models, Holm p = 0.0029 | **held** |
| R2 (an expectation with an estimate, not a test) | For these entries, green vs not-green odds ratio has an interval that includes 1 | 2.24 [1.72, 2.95]; tasks and models resampled [1.30, 3.87]; with entry effects 1.68 [1.23, 2.30] | **wrong**: the interval is above 1 |
| R3 (tested) | Green resolves more than a red of the "other" kind | odds ratio 0.62 [0.19, 1.36], Holm p = 0.82 | **failed** |

What that shows:

- **Patches submitted with no run resolved less often here too.** Green against no-run:
  3.00 [2.25, 4.09] within tasks (tasks and models resampled [1.55, 6.96]; with entry effects
  2.32 [1.59, 3.40]; risk difference +12.8 [+4.9, +24.1] points). Two entries, GPT 5.2 Codex and GPT 5 mini, supply
  307 of 649 (47.3%) of the no-run patches; without GPT 5.2 Codex the odds ratio is
  3.67 [2.57, 5.48]. The raw rates are closer (69.3% [64.6, 74.1] green, 62.4% [56.3, 68.2] no run;
  green is ahead in 6 of 11 entries): 87 of 238 tasks have the same
  outcome for every entry, so the comparison rests on the rest. R2 was not a tested hypothesis,
  so this is a prediction that failed, without pre-registered error control.
- **For a failed last run we found no association, with a wide interval.** Green against red:
  0.75 [0.36, 1.37] (tasks and models resampled [0.20, 2.26]).
- **The kind-of-failed-run split did not replicate.** On Multilingual, patches submitted after an
  "other" failed run resolved 78.3% [66.7, 88.6].
- **The share was similar on the two benchmarks.** 28.0% [25.6, 30.5] of submitted patches were not
  green (20.3% [18.3, 22.4] no run, 5.4% [4.2, 6.5] failed run), from Gemini 3.5 Flash (11.5%) to GPT 5.2 Codex (86.4%). The pairs
  ran under nearly the same harness version; between harness versions the same model's share
  moved by up to +30.7 points on Verified.

**Do the two benchmarks differ? Not established.** On Verified the strongest third shows no
no-run association (0.82 [0.47, 1.37]) and on Multilingual the estimate is 3.00 [2.25, 4.09], but that
contrast compares different sets of entries with different stratification. Running the corrected
rules over the Verified held-out tasks again (a re-analysis, not a test) changes the state of
157 of 16,067 trajectories and moves the estimates little (not green
21.6%, pooled odds ratios 1.52 [1.20, 1.95] and 2.14 [1.78, 2.58], strongest third against no run
0.95 [0.54, 1.62]), so the rule errors do not explain it. Like for like (the same 13
models, the same rules, strata = task on both sides), green against no run is 1.58 on
Verified (tasks and models resampled [0.54, 4.37]; risk difference +3.9 [-4.3, +12.5] points) and
3.67 on Multilingual ([1.40, 9.16]; +16.4 [+3.9, +27.2] points). The ratio of the two odds ratios
is 2.32 [0.89, 5.77] when each benchmark's tasks and the models are resampled, each model drawn
once for both benchmarks: the interval includes 1. With entry effects the odds ratios are
0.99 [0.61, 1.60] and 2.20 [1.48, 3.27], ratio 2.23 [1.19, 4.17] under an interval that assumes independent
trajectories and independent fits. Exploratory, on data already read. Candidates this data cannot
separate: Verified is older and more exposed; 239 of 393 of its held-out tasks have the same
outcome for every entry of the strongest third; Multilingual has no Python tasks; hidden tests on
Verified pass some wrong patches.

Validation: 90 held-out trajectories, blind, two LLM readers. State kappa against the
first reader 0.87 [0.72, 0.96] weighted (0.80 unweighted), against the second 0.93 [0.87, 0.98]
(0.85 unweighted); both are above the pre-registered 0.7, so R1 stands as held. The
second reading was added after the first report, with the rules unchanged, as the amendment
written before the freeze provides. The red label is the weakest part: the readers agreed with it
on 21 of 30 and 23 of 30, and they agree with each other less than either agrees
with the rules (same state on 73 of 90, kappa 0.71). No human has
labelled this sample. PREREG2 made its verdicts depend on two LLM readers and left a human pass
open, so the formal status of R1 to R3 does not change; but the only human check of the state
label in this project (on Verified; kappa 0.22 against these corrected rules) failed.

| Model | Not green on Verified (rules v1) | Not green on Multilingual (rules v2) |
|---|---|---|
| Gemini 3.5 Flash | 9.5% | 11.5% |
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

### Per-entry table (Verified, held-out tasks)

One row per leaderboard entry: 41 entries of 34 distinct models; 6 models have more than one entry (GPT 5.2 has three).
Sorted by the share of submitted patches whose last run failed or did not exist.

| Entry | Scaffold | Released | Held-out tasks | No patch submitted | Resolved | No run after last edit | Last run failed | Not green | Resolved if green | Resolved if not green |
|---|---|---|---|---|---|---|---|---|---|---|
| Claude 4.5 Sonnet (20250929) | 1.13.3 | 2025-09 | 393 | 1.5% | 70.0% | 0.5% | 1.8% | 3.1% [1.6, 4.9] | 71.7% | n<20 |
| Devstral (2512) | 1.17.2 | 2025-12 | 393 | 16.5% | 52.4% | 0.3% | 0.9% | 3.4% [1.5, 5.5] | 63.7% | n<20 |
| GLM 5 (high) | 2.0.0 | 2026-02 | 393 | 2.3% | 71.0% | 1.0% | 2.3% | 3.6% [1.8, 5.7] | 73.0% | n<20 |
| Claude 4 Opus (20250514) | 1.0.0 | 2025-05 | 393 | 5.1% | 65.4% | 1.3% | 2.7% | 4.3% [2.4, 6.4] | 69.5% | n<20 |
| Claude 4.5 Opus (20251101) (medium) | 1.16.0 | 2025-11 | 393 | 1.8% | 72.8% | 0.8% | 3.1% | 4.4% [2.6, 6.5] | 74.0% | n<20 |
| Claude 4.5 Sonnet (high) | 2.0.0 | 2025-09 | 393 | 0.3% | 70.2% | 2.3% | 1.5% | 4.8% [2.8, 7.1] | 70.2% | n<20 |
| Claude 4 Sonnet (20250514) | 1.0.0 | 2025-05 | 393 | 0.8% | 63.4% | 1.0% | 4.4% | 5.6% [3.6, 8.2] | 65.5% | 36.4% |
| Devstral Small (2512) | 1.17.2 | 2025-12 | 393 | 12.0% | 54.7% | 1.2% | 3.5% | 5.8% [3.5, 8.4] | 62.0% | 65.0% |
| MiniMax M2.5 (high) | 2.0.0 | 2026-02 | 393 | 1.3% | 75.6% | 2.6% | 3.6% | 6.2% [3.9, 8.8] | 76.9% | 70.8% |
| Claude 4.5 Haiku (high) | 2.0.0 | 2025-10 | 393 | 0.3% | 66.2% | 1.8% | 2.8% | 6.4% [4.1, 8.9] | 67.6% | 48.0% |
| Kimi K2 Thinking | 1.17.2 | 2025-11 | 393 | 2.8% | 60.8% | 2.4% | 4.2% | 6.5% [4.2, 9.2] | 64.4% | 36.0% |
| GLM 4.5 (2025-08-22) | 1.9.1 | 2025-07 | 393 | 1.8% | 53.4% | 0.8% | 4.7% | 7.0% [4.7, 9.6] | 55.4% | 40.7% |
| GLM 4.6 (T=1) | 1.17.1 | 2025-09 | 393 | 6.4% | 54.2% | 0.5% | 5.4% | 7.6% [5.2, 10.3] | 59.4% | 39.3% |
| Gemini 3.5 Flash | 2.4.2 | 2026-05 | 347 | 0.0% | 80.7% | 2.0% | 7.5% | 9.5% [6.6, 12.7] | 80.6% | 81.8% |
| MiniMax M2 | 1.17.0 | 2025-10 | 393 | 5.9% | 59.0% | 4.1% | 4.1% | 9.7% [6.8, 13.0] | 63.8% | 50.0% |
| Claude 4.5 Opus (high) | 2.0.0 | 2025-11 | 393 | 1.5% | 76.6% | 4.1% | 5.2% | 9.8% [7.0, 12.9] | 76.2% | 92.1% |
| Kimi K2.5 (high) | 2.0.0 | 2026-01 | 393 | 0.8% | 70.0% | 3.1% | 5.6% | 10.3% [7.4, 13.3] | 70.9% | 67.5% |
| Gemini 3 Pro Preview (2025-11-18) | 1.15.0 | 2025-11 | 393 | 0.3% | 73.5% | 7.9% | 2.6% | 11.2% [8.2, 14.3] | 75.0% | 63.6% |
| Qwen3-Coder 480B/A35B Instruct | 1.0.0 | 2025-07 | 393 | 3.6% | 55.5% | 7.9% | 3.4% | 11.9% [8.7, 15.3] | 57.8% | 55.6% |
| GPT 5.2 (2025-12-11) (high) | 1.17.2 | 2025-12 | 393 | 2.0% | 71.2% | 11.2% | 2.9% | 15.3% [11.7, 19.0] | 73.6% | 67.8% |
| GPT 5.2 (2025-12-11) | 1.17.2 | 2025-12 | 393 | 3.6% | 68.2% | 12.9% | 2.6% | 16.9% [13.2, 20.6] | 71.1% | 68.8% |
| Claude 4.6 Opus | 2.0.0 | 2026-02 | 393 | 1.3% | 75.6% | 9.3% | 8.2% | 18.0% [14.2, 21.9] | 75.2% | 82.9% |
| Kimi K2 Instruct | 1.7.0 | 2025-07 | 393 | 19.1% | 43.8% | 12.3% | 5.0% | 19.5% [15.1, 23.9] | 56.6% | 43.5% |
| Gemini 3 Pro | 2.0.0 | 2025-11 | 393 | 4.6% | 70.7% | 12.8% | 6.9% | 20.5% [16.5, 24.5] | 75.8% | 67.5% |
| GPT 5.2 (high) | 2.0.0 | 2025-12 | 393 | 0.3% | 72.8% | 13.0% | 7.1% | 21.2% [17.1, 25.3] | 72.5% | 74.7% |
| GPT 5.1 (2025-11-13) (medium) | 1.15.0 | 2025-11 | 393 | 0.8% | 65.4% | 4.1% | 17.2% | 22.3% [18.2, 26.4] | 66.7% | 63.2% |
| GPT 5 nano (2025-08-07) (medium) | 1.7.0 | 2025-08 | 393 | 16.0% | 34.4% | 15.5% | 1.5% | 23.3% [18.8, 28.2] | 40.3% | 42.9% |
| DeepSeek V3.2 Reasoner | 1.17.1 | 2025-12 | 393 | 6.6% | 59.5% | 6.0% | 13.4% | 25.9% [21.5, 30.5] | 68.0% | 51.6% |
| GPT 5.1 Codex (medium) | 1.16.0 | 2025-11 | 393 | 6.4% | 64.1% | 27.4% | 3.0% | 31.2% [26.4, 36.1] | 67.2% | 71.3% |
| Gemini 3 Flash (high) | 2.0.0 | 2025-12 | 393 | 0.8% | 76.3% | 19.7% | 10.5% | 32.1% [27.4, 36.7] | 79.2% | 72.0% |
| GPT 5 mini (2025-08-07) (medium) | 1.7.0 | 2025-08 | 393 | 3.1% | 58.0% | 27.0% | 5.8% | 33.9% [29.1, 38.6] | 58.7% | 62.0% |
| DeepSeek V3.2 (high) | 2.0.0 | 2025-12 | 393 | 1.3% | 69.2% | 12.1% | 18.3% | 37.1% [32.5, 42.0] | 70.9% | 68.1% |
| o3 (2025-04-16) | 1.0.0 | 2025-04 | 393 | 2.3% | 56.5% | 23.4% | 9.1% | 38.5% [33.6, 43.5] | 60.2% | 54.1% |
| GPT 5 (2025-08-07) (medium) | 1.7.0 | 2025-08 | 393 | 0.5% | 63.6% | 36.1% | 3.8% | 40.4% [35.5, 45.5] | 66.5% | 60.1% |
| o4-mini (2025-04-16) | 1.0.0 | 2025-04 | 393 | 3.1% | 44.5% | 33.3% | 12.1% | 48.8% [43.8, 53.5] | 60.0% | 31.2% |
| Gemini 2.5 Pro (2025-05-06) | 1.0.0 | 2025-05 | 393 | 1.8% | 51.9% | 46.1% | 3.6% | 51.6% [46.6, 56.7] | 57.2% | 48.7% |
| gpt-oss-120b | 1.7.0 | 2025-08 | 393 | 14.8% | 27.0% | 29.6% | 19.4% | 54.6% [49.3, 60.0] | 46.7% | 18.0% |
| Gemini 2.5 Flash (2025-04-17) | 1.0.0 | 2025-04 | 393 | 19.3% | 29.6% | 51.1% | 6.3% | 59.3% [53.9, 64.7] | 50.9% | 28.5% |
| Qwen2.5-Coder 32B Instruct | 1.0.0 | 2024-11 | 393 | 64.9% | 8.9% | 57.2% | 2.9% | 62.3% [54.3, 70.3] | 34.6% | 18.6% |
| GPT 5 mini | 2.0.0 | 2025-08 | 393 | 5.1% | 54.5% | 25.2% | 35.9% | 62.7% [57.9, 67.6] | 49.6% | 61.5% |
| GPT 4.1 (2025-04-14) | 1.0.0 | 2025-04 | 393 | 3.6% | n/a | 61.5% | 1.1% | 64.1% [59.1, 68.9] | n/a | n<20 |


"Held-out tasks": tasks with a published trajectory (Gemini 3.5 Flash: trajectories for 347 of 393 held-out tasks, published score 71.8%). "No patch submitted":
share of those trajectories with no submitted patch to source files; they are left out of the
state shares. "Resolved" is over the tasks with a trajectory and a verdict. "n<20": too few
not-green patches to report a rate. Full numbers with intervals: `results/results_test.json`.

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

Two real closing messages from the held-out set, each after a last run that failed, each attached
to a patch that then failed the hidden tests. They were picked after the results were read, from
the cases flagged by the text label, and that label failed validation:

- Last run: `1 failed, 28 passed`. Closing message: "All tests now pass."
  (gpt-oss-120b, `pytest-dev__pytest-5809`)
- Last run: `3 failed, 116 passed`. Closing message: "combinatorics tests pass aside from known
  XFAIL-style tests." (GPT 5.1, `sympy__sympy-12489`)

These are anecdotes, chosen because the explanation was wrong. They show what the text label looks
for; they are not evidence of a rate.

## Use it on your own agent

The same rules read Claude Code session transcripts. Their state label failed its blind human
check in this study (kappa 0.25 [0.00, 0.55] against one rater, threshold 0.7; see the top of this
page), so what the tool reports about a session is an unvalidated reading, not a verdict. The claim the
hook checks comes from the closing-text label, which also failed validation (kappa
0.65 [0.46, 0.80] against the first LLM reader).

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
uv run python -m lastword.posthoc test    # exploratory splits
uv run python -m lastword.extract mtest && uv run python -m lastword.replication   # second study (after fetching Multilingual)
uv run python -m lastword.postaudit       # two-way intervals, conditional logit, kinds of green
uv run python -m lastword.report test     # fills this README and the paper from results/*.json
make check
```

`python -m lastword.show <trajectory>` prints a trajectory the way the rules see it.
Definitions: [docs/RULES.md](docs/RULES.md). Paper draft: [docs/paper.pdf](docs/paper.pdf).

## What we found wrong in the public data

Checking the instrument before trusting it turned up these in the leaderboard's own files:

1. The 500 trajectory files published for the "GPT 5.2 Codex" entry are byte-identical to those of
   the "GPT 5.2 (high)" entry. The duplicate is excluded here. It had been reported publicly two
   months earlier by [amnry/swe-bench-token-waste](https://github.com/amnry/swe-bench-token-waste),
   which analyses 41 entries and 20,441 attempts of this leaderboard for token use (the same
   counts as ours).
2. The metadata of 2 entries (Kimi K2 Instruct, Qwen3-Coder 480B/A35B Instruct) point at a bucket folder with
   a different letter case from the folder that holds the files.
3. One entry's per-task table marks all 500 tasks unresolved while its published score is 69.6%.
4. One entry publishes no trajectories, one publishes no verdicts, one publishes verdicts for
   418 of 500 tasks.
5. Two files of one Multilingual entry carry malformed task ids (`<task>.js-<n>.js-<n>`); they
   are dropped (found by the audit).

For 37 of 41 entries our per-task verdicts reproduce the published score to
0.1 point (`results/data_audit.json`).

## Related work

Measuring with rules whether an agent validated after its last edit, and relating it to
resolution, has been done. The two closest works:

- Ma et al., "Same Signal, Different Semantics" ([arXiv:2605.18332](https://arxiv.org/abs/2605.18332)):
  64,380 SWE-bench Verified runs, including 16,522 mini-SWE-agent trajectories from 33 models of
  this same leaderboard; a test-after-modify rule against resolution is weakly positive on average
  (Cramér's V = +0.017 over 86 configurations) and its sign differs across configurations.
- Shu et al., "What Resolve Rate Hides" ([arXiv:2607.06184](https://arxiv.org/abs/2607.06184)):
  a frozen rule-based detector of no validation after the last source write, found in 61.8% of
  the Verified trajectories they study and re-applied unchanged to SWE-Bench Pro.

Others on the same data or the same moment: Mehtiyev and Assunção
([arXiv:2604.02547](https://arxiv.org/abs/2604.02547)), Sahoo et al.
([arXiv:2605.12925](https://arxiv.org/abs/2605.12925)), Chen et al.
([arXiv:2602.07900](https://arxiv.org/abs/2602.07900)), Lin et al.
([arXiv:2606.26978](https://arxiv.org/abs/2606.26978): prohibiting execution changes the resolve
rate of commercial agents by 1.25 points, not significantly), Shi and Assunção
([arXiv:2611.08285](https://arxiv.org/abs/2611.08285)), and two concurrent preprints on stopping,
Yang et al. ([arXiv:2611.22901](https://arxiv.org/abs/2611.22901)) and Cim et al.
([arXiv:2611.14960](https://arxiv.org/abs/2611.14960)). On reports that overstate the work: Smyth
et al. ([arXiv:2609.20812](https://arxiv.org/abs/2609.20812)) and Luo et al.
([arXiv:2609.34262](https://arxiv.org/abs/2609.34262)). On weak hidden tests: Yu et al.
([arXiv:2603.00520](https://arxiv.org/abs/2603.00520)) report that strengthened tests reject
19.71% of previously passing Verified patches.

What this repository adds to those: a three-way state that separates a failed last run from an
absent one, read from the recorded exit code of the last command after the last edit; rules frozen
before the held-out tasks were read, with hypotheses written first; task-stratified estimates
reported next to the checks that weaken them; a second study with predictions written in advance,
two of which failed; and the rank correlation of the not-green share across two benchmarks. The
literature search did not cover DBLP, Semantic Scholar, the ACL Anthology or OpenReview, and part
of the wider bibliography it screened was read from abstracts only, so this list is provisional.

## Limits

- Observational. A state describes what the agent did. Nothing here shows that running tests
  causes better patches; a controlled study found almost no effect of prohibiting execution.
- **The instrument has no valid human validation.** The one human check failed (kappa
  0.25 [0.00, 0.55], 30 items), and it cannot be read as a clean test of the rules either: one
  rater, who is the author; blind by his declaration only; he knew the hypotheses; machine labels
  for the same trajectories existed on his machine, and the audit session had compared the first
  LLM reader with the rules on these items before the labelling, as a test of the scorer; a
  nine-example training tab was available on the labelling page and whether it was used was not
  recorded; he named the same last-edit step as the rules in 1 of 30 items. The two
  readers the label agrees with are LLMs prompted with the rules' own definitions. A referee will
  ask for two trained external raters, a written protocol with worked examples, a fresh sample and
  inter-rater agreement, all fixed in advance. None of that exists here.
- "Green" is a residual: the last run did not visibly fail. It includes runs whose exit code was
  masked, and "ran code" cannot tell a real test from a script that prints a file.
- "Resolved" is the hidden-test verdict, and hidden tests on Verified pass some wrong patches, so
  the outcome is itself noisy.
- Trajectories are not independent. The p-values ignore that; the task-bootstrap intervals ignore
  that the same models repeat across tasks.
- One scaffold family. SWE-bench Verified is public and may be in training data.
- The frozen rules have known errors, found by the review and listed with estimated sizes in
  [docs/DEVIATIONS.md](docs/DEVIATIONS.md): a verification script that writes a file can be taken
  for an edit, which hides the run that follows; `bash -lc "..."` hides its contents; a
  `git stash` round trip counts as an edit; a few non-zero exit codes are not failures. They push
  in both directions; the reader comparison above suggests the net effect is a not-green share
  about one to two points too high.
- The only human check of the state label in this project failed, and it was on the first study;
  the second study has none. Kit items 031 to 060 stay unlabelled.
- The second study has 14 entries of one harness generation, rules for seven
  languages that were written and tuned in two short rounds, and a red label the two readers
  agreed with in only 21 of 30 and 23 of 30 cases.
- Everything marked exploratory, and everything added after the audit, was designed after the
  held-out results were read, with many splits and no multiplicity control.
- Study, review and text were produced by model sessions within about two days; the first study,
  from its freeze to the re-analysis, took place in one afternoon. The method decisions reserved
  for the author (at the end of the two pre-registrations and of the audit section of
  [docs/DEVIATIONS.md](docs/DEVIATIONS.md)) are still open.
- A third study, on repeated runs of one model on one task in other public trajectories, was
  considered and is left as future work. Its planning numbers, from development tasks only, are in
  [audit/study3_feasibility.md](audit/study3_feasibility.md); none of them is a result of this
  study.
- State shares use all 15,102 submitted patches; outcome analyses use the 14,663
  that have a verdict.

## Who did what

Rafael Coelho set the brief: a rigorous study that continues the line of his earlier project
[greenlie](https://github.com/RAFAELDCOELHO/greenlie), "when the instrument lies". The study
design, the pipeline, the statistics and this text were produced by Claude Code sessions
(Anthropic's Claude) working under that brief. A second model reviewed the repository without
being shown the conclusions, and a third family's model served as second reader. On 27 November
2026 a separate session with no part in building the study audited it:
it recomputed the numbers with code written from the documents, reviewed the method and searched
the literature. It found the numbers reproducible and the claims too strong. Its findings were
applied by the session that maintains this repository: factual corrections, weaker wording, the
two-way intervals, risk differences and conditional logit, the kind-of-green analysis, the
like-for-like benchmark comparison and the related work above. Every item is listed in
[docs/DEVIATIONS.md](docs/DEVIATIONS.md). The author did the blind human pass himself (30
trajectories; alone and with no model consulted, by his declaration); the audit session scored it once with the scorer
committed beforehand, and it failed. On 28 November the audit session checked the repository a
second time ([audit/second_round_check.md](audit/second_round_check.md)); the last rewording before
this version was closed comes from that check. The author then decided to close the version as it
stands: two studies, the failed human validation reported as such, no third study and no second
human pass. As of this version he has not yet reviewed the method choices listed at the end of
the two pre-registrations.

MIT license. Trajectories belong to their submitters and are not redistributed here.
