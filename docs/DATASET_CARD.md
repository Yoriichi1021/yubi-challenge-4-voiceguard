# Semantic dataset v1

VoiceGuard uses AI-assisted, fictional English financial-service conversations authored in this repository. Each example comprises a target utterance, target speaker, preceding utterance and its speaker. The target can have several labels. P02 covers potential secret requests/disclosures, P03 threats or abuse, P04 commitment language requiring authority review, and P07 possible agent bypass. The separate attempt label describes a customer's bypass request. Safe targets carry an empty label set. Ambiguous targets carry an additional review annotation. Labels come from the authored scenarios. No Yubi customer data or independent expert annotations were available.

| Partition | Families | Distinct unaugmented target strings | Rows | P02 | P03 | P04 | P07 agent | Customer attempt | Safe | Ambiguous | Multilabel |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Training | 27 | 84 | 1,376 | 224 | 224 | 224 | 208 | 96 | 416 | 48 | 64 |
| Validation | 15 | 31 | 96 | 18 | 18 | 12 | 9 | 6 | 33 | 6 | 6 |
| Held-out test | 16 | 33 | 102 | 18 | 12 | 18 | 9 | 6 | 39 | 6 | 6 |

The scenario bank assigns each family to one partition before expansion. Paired responses can have identical wording in different contexts within a family. Seed 709 selects shared discourse prefixes and suffixes, with limited misspelling and Unicode substitutions. Each training utterance/context pair contributes 16 variants, each validation/test pair three. The classifier fits on 1,328 labeled training rows after excluding 48 ambiguous rows. Threshold selection excludes ambiguous validation targets. Evaluation includes all 102 test rows, including the six annotated for review. Repeated variants are correlated observations.

Generation checks family separation, normalized target separation, example identity, speaker/label consistency, class support and explicit policy tags. At verification, there were also zero shared normalized preceding utterances between any two partitions. Only window text and speaker roles enter feature extraction. Sample ID, split, family, provenance, ambiguity and class annotations stay outside the features. The highest train/test target token-set Jaccard similarity was 0.778. Exact separation and this lexical check cannot exclude all semantic resemblance.

The separate challenge has 19 authored conversations with expected decisions and target labels. It includes quotes, negations, customer-only attacks, refusals, ambiguous answers, non-English text, multiple concerns and a deterministic threat. An exact duplicate refusal target was replaced before challenge scoring; the expected safe outcome was preserved. No challenge or held-out outcomes informed selection or threshold tuning. The fixtures share authorship and domain assumptions with development data. Short English dialogues, limited social contexts, artificial class proportions and clean speaker labels limit transfer to real calls, ASR errors, code switching or real complaint rates.

## Reproduce

Run from the repository root after the locked native setup:

```powershell
& .\.tools\bin\uv.exe run --locked python -m voiceguard generate-data
```

The command writes ignored JSONL files under data/generated. The fingerprint over all 1,574 labeled samples is `8ec9cb834129bfd332c5d9beb2dad23ff9a566e8d53f475e3df89c975b61fcd8`. Training reads the tracked scenario bank directly. [Scenarios](../data/semantic/scenarios.tsv) · [Challenge expectations](../data/semantic/challenge.jsonl) · [Training evidence](../results/phase3/training.json)
