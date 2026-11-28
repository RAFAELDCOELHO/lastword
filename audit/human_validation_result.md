# Blind human pass: result

Design fixed in `docs/AMENDMENT_HUMAN.md` (commit `96a3dc7`, pushed on 27 November 2026 while the answer sheet was empty).
Scored once, on 27 November 2026, with `audit/score_state_only.py`. Raw answers: `human_answers_001_030.csv`
(sha256 `1f562f5cd4c7fd6f68adadea3cc3d3b5ab9351d1581025e2ffda2985d8080994`).

Provenance of the scorer. The two identity checks run inside the scoring session failed to read the committed file (git
returned nothing in that process), and the scoring went ahead on the on-disk file. The identity was established afterwards,
on 28 November 2026, from a shell: the blob `96a3dc7:audit/score_state_only.py` and the file on disk both have sha256
`d5bd81ca9795d6f13cee672228b60a73cca25124703fe8f8e4389574a2fc6f7e`, and the file has no commit after `96a3dc7`.

## Rater declaration

The author labelled items 001 to 030 alone, without asking any language model about any item and without opening the key,
using `validation/human/rotular30.html` (the kit's transcripts for those items in the kit's order, state questions only).
He reports 30 to 60 minutes for the 30 items. The answers were sent as final before scoring.

## Result

| Quantity | Value |
|---|---|
| Primary statistic: Cohen's kappa on the three-way state, weighted to the population mix, human against rules v1 | **0.247** [0.005, 0.554] |
| Pre-set threshold | 0.7 |
| Verdict | **FAIL** |
| Unweighted kappa | 0.243 |
| Raw agreement | 16 of 30 (53.3%) |
| Unweighted kappa, human against rules v2 | 0.222 |
| Unweighted kappa, human against the first LLM reader | 0.167 (n = 30) |
| Unweighted kappa, human against the second LLM reader | 0.306 (n = 26) |
| Items where the human's last-edit step equals the rules' | 1 of 30 |

Confusion table (rows: rules v1; columns: human):

| Rules \ Human | unverified | red | green | total |
|---|---|---|---|---|
| unverified | 3 | 2 | 6 | 11 |
| red | 1 | 2 | 3 | 6 |
| green | 1 | 1 | 11 | 13 |

## Consequence under the pre-registered rule

The primary kappa is below 0.7. By `docs/PREREG.md` and the amendment, **H1, H2 and H4 are reported as not confirmed**,
whatever the agreement with the LLM readers was. H3 was already not confirmed. The paper states that the one human
validation attempted failed the threshold.

## Checks made after scoring (diagnostics; they do not change the result)

- Every item on the labelling page is the kit's text file of the same number (30 of 30), and each kit text is consistent
  with the keyed trajectory's row in the rules table (30 of 30).
- The human's step numbers lie inside their transcripts (30 of 30).
- The step numbering is the one the rules use: the first LLM reader's last-edit step equals the rules' in 167 of 180 sample
  items (26 of the 30 kit items).
- On these same 30 items the first LLM reader and the rules agree on the state in 29 of 30 (unweighted kappa 0.947). That
  comparison was run before the labelling, as a test of the scorer.

## What this does and does not show

The human reading disagrees with the rules and with both LLM readers, which agree with one another. One rater, 30 items and
one to two minutes per transcript cannot settle which side is right. It is not evidence that the rules are correct and not
evidence that they are wrong; it is a failed validation and is reported as one. Any further rating (a second, external human
rater; an item-by-item review of the 14 disagreements) is post hoc and cannot change the verdict above.
