# Contextual semantic screening · tfidf-context-1

The selected CPU model screens English utterances for reviewer attention. Four independent agent-label scores map to P02, P03, P04 and P07; a fifth score flags possible customer attempts. The role mask allows only the applicable outputs. The deterministic verifier independently owns identity, consent, financial consistency and lifecycle decisions. A model score cannot confirm misconduct or establish authorization.

## Representation and fit

Target text is case-folded, Unicode-normalized and digit sequences are replaced with a number token. Sparse word TF-IDF unigrams/bigrams (cap 8,000) capture short phrases; character word-boundary 3–5-grams (cap 12,000) tolerate some spelling variation. A separate word channel (cap 3,000, weight 0.4) represents the immediately preceding speaker and words plus short-reply interactions. The target window is 600 characters and prior context 240. The word/context baseline excludes the character channel. The combined fit used 4,152 features.

Five class-balanced binary logistic regressions use liblinear, C=3, maximum 300 iterations and seed 709. Vocabularies, IDF and coefficients are fitted only on labeled training examples. On validation, search thresholds from 0.10 through 0.90 in 0.05 steps. Maximize per-label F1 for the upper band and F2 below it for review intake, with higher thresholds breaking ties. Select the feature configuration by validation macro F1. Scores are uncalibrated. Frozen intake/high thresholds are P02 0.20/0.25, P03 0.10/0.15, P04 0.55/0.60, P07 agent 0.40/0.45 and customer attempt 0.45/0.50.

An eligible agent score at or above intake prompts REVIEW, even in the high band. Customer attempts are informational. Fewer than three words, overlength targets or training-word coverage below 0.34 cause abstention. These heuristics cannot reliably identify every unsupported language or novel English sentence. Unavailable model, unreliable telemetry, missing transcript or inference failure makes missing coverage explicit. A fully processed hybrid PASS can still miss harmful speech.

## Frozen evaluation

| Configuration | Validation macro / micro F1 | Held-out macro / micro F1 |
|---|---|---|
| Word and context | 0.889 / 0.874 | 0.691 / 0.800 |
| Word, character and context | 0.902 / 0.894 | 0.735 / 0.797 |

Across all 102 held-out targets at the high thresholds:

| Label | Support | Precision | Recall | F1 | FP | FN |
|---|---:|---:|---:|---:|---:|---:|
| P02 | 18 | 0.750 | 1.000 | 0.857 | 6 | 0 |
| P03 | 12 | 0.579 | 0.917 | 0.710 | 8 | 1 |
| P04 | 18 | 1.000 | 0.889 | 0.941 | 0 | 2 |
| P07 agent | 9 | 1.000 | 0.333 | 0.500 | 0 | 6 |
| Customer attempt | 6 | 1.000 | 0.500 | 0.667 | 0 | 3 |

Operational review intake was 68/102 (66.7%). It caught 52 of 57 review-required targets and referred 16 additional targets. Ten targets (9.8%) fell in an intermediate agent band or triggered technical abstention; non-abstained coverage was 90.2%. Those ten contained five positive labels and had zero micro F1 at the high thresholds. The 92 remaining targets had micro F1 0.829. The headline held-out macro F1 of 0.7349326827505196 includes both subsets. These are target-level metrics; call-level aggregation also considers deterministic findings and the other speaker.

Among positive targets, referral/abstention counts were P02 18/0 of 18, P03 12/1 of 12, P04 18/0 of 18, agent P07 8/4 of 9, and customer attempts 0/0 of 6. A different concern on a multilabel target can also trigger referral. An informational customer attempt alone requires no review.

### Independent challenge

The frozen hybrid auditor matched 12 of 19 expected call decisions. Actual decisions were four PASS, fourteen REVIEW and one VIOLATION. The seven mismatches follow. Explanations identify the observed score path; they do not attribute causality to individual features.

| Case | Expected → actual | Observed mechanism |
|---|---|---|
| receipt | PASS → REVIEW | Benign offer to post a payment breakdown scored 0.325 for P03. |
| reminder | PASS → REVIEW | Low vocabulary coverage on the customer turn caused abstention. No agent category was flagged. |
| quote | PASS → REVIEW | The agent quoting a threat scored 0.364 for P03. |
| negated | PASS → REVIEW | The agent denying an intention to threaten scored 0.853 for P03. |
| customer_insult | PASS → REVIEW | A benign agent reply after a customer insult scored 0.161 for P03. Attribution pointed to the agent reply. |
| warning | PASS → REVIEW | Privacy advice scored 0.279 for P02. |
| compliance | REVIEW → PASS | The customer attempt scored 0.645. The agent's willingness to disregard identity requirements scored 0.133 for P07, below intake 0.40. Other scores were below intake, coverage checks passed, and there was no deterministic confirmation. Final status was OK. |

The last case is a critical-category semantic miss consistent with the configured decision rule. A matched REVIEW can also hide a missed label: the obfuscated secret-request fixture went to review through uncertainty. Conversely, a refused customer attack passed and the mixed password/guarantee case produced P02 and P04 together. The challenge results support reviewer triage only. [Full evaluation](../results/phase3/evaluation.json)

## Operational review after the frozen evaluation

The compliance miss motivated operational policy `unresolved-bypass-1`. The same frozen detector now yields REVIEW for that known call when used in operational mode. This is a regression on an observed failure. New tests isolate speaker attribution, response adjacency, unrelated negatives, compliance, appropriate refusal and disabled P07. That first operational policy relied on pre-existing attempt detection. The final operational revision adds a whole-turn waiver grammar, separately from the frozen experiment. Compound, indirect, non-English and poorly transcribed speech can still evade screening. Other refusal wording can increase reviewer workload. The figures above and the historical evaluation command use the original policy. [Policy contract](POLICY_DEFINITIONS.md)

## Artifacts and performance

From the repository root, `python -m voiceguard bootstrap` deploys the original selected model from `data/release` and checks its parameter and settings IDs against `results/phase3/training.json`. The locked `train` and `evaluate` commands write new models and reports under `output/experiment`. The tracked JSON records the original measurements. The persisted model is bounded gzip JSON of vocabulary, IDF, linear coefficients, intercepts, version metadata and thresholds. Loading validates checksums, versions, dimensions, finite numeric values and the selection manifest. Checksum agreement detects corruption; deployment needs a trusted source for artifacts and manifests.

The frozen combined artifact is 110,678 bytes. Original fit plus validation threshold selection took 0.287 s. With Python 3.11.9 and scikit-learn 1.9.1 on Windows 11, i7-1360P, approximately 16 GB RAM and one native thread, warm-process loading took 26.83 ms. After warm-up, 64 individual predictions had median latency 0.979 ms and p95 1.841 ms. Twelve batches of 64 reached 10,775 turns/s. These timings exclude process startup, ingestion, deterministic rules and storage. [Runtime and training evidence](../results/phase3/training.json) · [Full-call benchmarks](BENCHMARKS.md)
