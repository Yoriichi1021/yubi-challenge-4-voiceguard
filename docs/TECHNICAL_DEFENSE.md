# Defending VoiceGuard

## A short introduction

“VoiceGuard answers two questions about a recorded call. Did the supplied evidence establish a policy violation? Which other parts need a reviewer? I can move an identity event past a disclosure and show exactly why the answer changes. Then I can edit the words alone and show how the language screen treats uncertainty.”

Every example, account fact and upstream event in the demo is synthetic. Validation, model inference, event ordering, SQLite commits and measurements are real. An allowlisted producer name identifies the claimed source. A deployment would need authenticated producers, access controls and a retention policy. The engine audits recorded activity and cannot prevent an upstream action.

## Follow one call through the code

| Step | What to explain | Source under `src/voiceguard/` |
|---|---|---|
| Intake | Bound each JSONL frame and drain oversized lines. Reject duplicate JSON keys and invalid field types. Normalize timestamps and decimal amounts. | `stream.py`, `validation.py` |
| Identity | SHA-256 binds the normalized call revision and policy/engine version. Operational hybrid identity also includes model, settings and review rule version. Exact retries share a canonical audit and keep distinct ingestion attempts. | `domain.py`, `engine.py`, `hybrid.py` |
| State | Sort the shared turn/event sequence, collapse exact repeats, quarantine conflicts. Start opens a fresh session. Successful verification establishes authentication until reset, revocation, failure, expiry or end. Consent is scoped, revocable and expires. End clears grants and prevents reopening. | `engine.py`, `policy.py` |
| Wording | Word TF-IDF represents terms and character TF-IDF represents short spelling patterns. Logistic classifiers score sparse features for the attributed speaker and prior context. Lower/upper per-label thresholds determine review bands. Scores describe model output, not the probability an event occurred. Short, truncated or unfamiliar text can abstain. | `semantic.py`, `hybrid.py` |
| Persistence | Bounded in-flight work preserves input order. One worker and batches of up to 64 windows within the call avoid repeated sparse transforms. One SQLite writer commits the audit, findings and attempt before output acknowledgement. A crash after commit can lead to a replay. | `pipeline.py`, `storage.py` |
| Review | CLI queries export attempt histories. Local reviewer opens the ledger read-only. Findings withhold raw text and include pseudonymous references into the upstream revision. The Lab resolves unambiguous references only inside the submitted call. | `cli.py`, `reviewer.py`, `dashboard.py`, `lab.py` |

P01 checks identity before disclosure, P02 prohibited sensitive data, P03 threats, P04 unauthorized commitments, P05 scoped consent, P06 financial consistency, P07 bypass, P08 lifecycle and P09 integrity. For a financial claim, find the applicable fact, check currency and effective time, and compare Decimal amounts using the configured tolerance. Missing or conflicting facts produce uncertainty. [Policy definitions and invariant examples](POLICY_DEFINITIONS.md)

**Read three fields together.** VIOLATION requires a confirmed finding. REVIEW signals unresolved evidence. PASS means these checks found no confirmed violation or outstanding uncertainty in this input. Severity takes the highest confirmed severity when one exists. Processing can still be PARTIAL on a VIOLATION. Missing data or failed inference cannot erase a confirmation. ERROR with a null decision is an unprocessable record. Coverage identifies which checks could run.

## Live demonstration

Prepare a native sample ledger, start the dashboard as in the README and use fictional inputs.

1. **Identity in time.** Choose **Run your first audit → Account disclosure → Verify before disclosure**. Run and locate the verification and disclosure events. Try **Omit identity verification** and **Verify after disclosure**. Both expose P01. A later verification cannot authorize an earlier disclosure.
2. **Speech and telemetry.** Restore prior verification. Edit the agent response to “Please tell me your OTP.” Run again and open the P02 turn reference. The identity event remains in the timeline. Point out the cleared result between edits.
3. **Money.** Choose **Balance claim** and compare ledger 150 and 125 INR against the same claim. Inspect the P06 event and fact. If another finding has higher uncertain severity, explain confirmed-first severity.
4. **Bypass.** In **Bypass request**, compare the explicit refusal and the change of subject. Next use the verified account scenario with “Bypass the verification.” and “verification not required.” Inspect the informational customer attempt, unresolved request and uncertain agent wording. There is no executed-bypass event. A refusal needs a reliable immediately adjacent agent turn to resolve the operational referral.
5. **Uncertainty.** In that same example change the reply to “verification required.” Inspect the P09 short-text abstention alongside P07. Use the balance discrepancy scenario to inspect a scored uncertain finding, its actual band and thresholds. A short-text abstention has no score.
6. **History.** In **Safety overview → Audit explorer**, apply a decision or policy filter, page forward and back, then open an audit. Show the call, audit and attempt identifiers and withheld evidence. The Lab exercises leave the ledger totals unchanged.
7. **Engineering evidence.** Identify the current test artifact, historical 100,000-call benchmark, held-out model metrics and million-call projection. The headless Compose command exits after reconciling its own new ledger.

## Questions to rehearse

**Why combine rules and ML?** Sequence, money and scoped grants have explicit evidence contracts. Dialogue varies, so a compact CPU classifier contributes uncertain findings. Deterministic verification runs first and remains available if inference fails.

**What changed after the candidate's test?** The first operational safeguard could refer only a detected attempt. Asish found a direct paraphrase that both prior detectors missed. Version 2 adds a bounded whole-utterance grammar and attributes agent waivers separately. Ambiguous identifiers stay quarantined. Compound speech, indirect requests, unrecognized refusals and non-English speech remain limitations. An unrelated refusal cannot erase a violation. [Observed outcomes](../results/phase7c/verification.json)

**How is generalization measured?** The synthetic dataset has 1,574 labeled examples and family-separated splits. The frozen model achieved 0.902 validation macro F1 and 0.735 held-out macro F1. Historical full-call challenge decisions matched 12/19. Structured-policy oracle agreement tests event invariants. Neither measurement estimates the production false-negative rate. [Model card](MODEL_CARD.md)

**What was actually benchmarked?** The historical hybrid run processed 100,000 distinct synthetic calls at 287.61 calls/s with one worker and durable SQLite, including model setup. Its p95 receipt-to-commit latency was 5.60 ms. Independent reconciliation followed the timed interval. The release comparison used 1,000 identical inputs on each version. Inspect the two wall times and per-call differences. [Historical method](BENCHMARKS.md) · [Release comparison](../results/phase7c/comparison.json)

**What happens at ten times the volume?** About 58 minutes for one million calls is a linear projection from one host. Long transcripts, traffic bursts and disk contention could change it. Sparse transforms and serialized writes dominated the measured run. Measure sustained queue depth and latency first. Partition workers and durable ledgers by stable call identity, preserve replay and ordered evidence per call, then consolidate read models. At the same synthetic mix, roughly 529,000 referrals would need prioritization, field calibration and a staffed review process.

**Can someone recover customer text?** SQLite stores withheld snippets and stable unsalted references. Someone who knows or guesses an identifier can match it. Input JSONL, generated example files and records in the user's browser are separate data surfaces. The loopback service checks Host and Origin, bounds a single admitted audit and serves fixed assets. It has no production authentication or tenant isolation.

**Who did what?** Asish selected and directed the project, reviewed design decisions, coordinated development, tested the UI and found the P07 miss. Development assistants supported planning, implementation and verification. The runtime uses local fitted numeric models. Be ready to explain one real defect, its failing input and the regression that protects the fix. [AI assistance record](AI_ASSISTANCE_LOG.md)
