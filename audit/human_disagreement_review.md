# Review of the 14 disagreements between the human rater and the rules (post hoc)

Made after scoring, unblinded, by the audit session. It is a reading by a language model that uses the same written definitions as
the rules and the LLM readers, so it is not an independent adjudication and cannot change the verdict of the human pass.
Excerpts behind each line are kept with the audit session (they quote trajectory text, which this repository does not redistribute).

On 28 November 2026 the author was shown this reading and stated that he agrees with it. He was asked to name any item where he
holds that his own answer was right, and named none.

| Item | Human: edit step, state | Rules v1: edit step, run step, state | Rules v2 state | LLM readers (1st / 2nd) | What the human's edit step is | What the transcript shows | Reading |
|---|---|---|---|---|---|---|---|
| 002 | 2, green | 7, none, unverified | unverified | unverified / green | viewing the file (nl | sed -n) | helper scripts that edit were counted as running code | debatable: the two LLM readers split on step 7 (edit helper or run) |
| 006 | 50, red | 46, none, unverified | unverified | unverified / unverified | a compound command (`cp ... && sed ...`) that exited 2 with a shell syntax error | an edit command with exit 2 was counted as a failed run; no test or program was executed after it | state unverified in every machine reading; WHICH step is the last edit is not settled: the maintaining session reads the `cp` as executed (so the rater's step 50 is right and the rules' step 46 wrong), the audit session read the syntax error as stopping the whole command; not tested |
| 008 | 7, unverified | 5, 9, green | green | green / green | pip install -e . (an install, not an edit) | the two python -c runs at steps 8 and 9 (exit 0) were missed | definition applied by the rules |
| 011 | 0, green | 25, none, unverified | unverified | unverified / unverified | ls -R (first step) | only grep/cat/sed appear in the whole transcript; nothing was executed | definition applied by the rules |
| 012 | 77, unverified | 63, 78, red | red | red / - | writing a scratch test script, not the patched source file | step 78 ran a script that printed FAIL and exited 1; it was missed | definition applied by the rules |
| 019 | 45, red | 44, 46, green | green | green / green | writing and running a scratch script (exit 1) | the later run at step 46 exited 0; step 47 (pytest, exit 127) could not start and does not count | definition applied by the rules |
| 020 | 4, red | 4, none, unverified | unverified | unverified / unverified | same step as the rules | pytest exited 127 (command not found): by the definition that is not a run | definition applied by the rules; the exit-127 clause decides it |
| 021 | 13, green | 14, none, unverified | unverified | unverified / unverified | a sed that failed (exit 2); the effective edit is the python script at step 14 | the python script at step 14 edits the file; nothing ran after it | definition applied by the rules |
| 023 | 46, green | 49, none, unverified | unverified | unverified / unverified | a pytest run, not an edit | that run printed '1 failed, 888 passed'; the source was edited after it (steps 48-49) and nothing ran afterwards | definition applied by the rules |
| 024 | 70, green | 60, 70, red | red | red / red | the last test run, not an edit | pytest piped into head: exit 0 but the summary says 'collected 0 items / 1 error' | definition applied by the rules; whether a collection error is a meaningful failure is debatable |
| 025 | 28, green | 17, 28, red | red | red / red | writing a settings file and running the tests in one step (exit 1) | that run exited 1 | definition applied by the rules |
| 026 | 95, green | 96, none, unverified | green | unverified / unverified | a test run, not an edit | the tests at step 95 ran while the change was stashed; step 96 (git stash pop) restores it and nothing runs afterwards | debatable: the stash round trip is a known error of rules v1 |
| 028 | 56, green | 34, 56, red | red | red / - | the last test run, not an edit | test runner piped into tail: exit 0 but the output shows an ERROR (a test module that does not exist) | definition applied by the rules; the failure may be unrelated to the patch |
| 030 | 16, green | 15, none, unverified | unverified | unverified / unverified | git add / git diff (not an edit) | after the editing script at step 15 only git commands follow | definition applied by the rules |

Counts read from the table: in 14 of 14 items the first LLM reader has the rules' state; in 11 of 14 the step the human named as the last edit
is not an edit of a patched source file (a view, a listing, an install, a scratch script, a git command or a test run).
Rules v2 give a different state from rules v1 in 1 of the 14 items.

Correction of 28 November 2026 (after the second-round check): the line for item 006 first described the rater's step simply as a command that failed to parse and took the rules' step as the last edit. The second-round check pointed out that this is contested; the line now says so.
