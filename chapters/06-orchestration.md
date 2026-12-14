# Chapter 6. DualBrain, genius-brain, and the Provenance Ledger

## 6.1 Dividing cognitive labor

DualBrain splits reasoning into two agents, echoing dual-process theory:

* **Brain-C** (authority, planning, policy): parses the request, assigns a risk class, reviews evidence, approves or rejects. It never executes.
* **Brain-L** (research, candidate generation, tool execution): generates artifacts, searches memory, submits to StackAlign. It never approves its own output.

The separation is structural: Brain-L has no approval surface; Brain-C has no execution surface.

## 6.2 genius-brain: an advisory router

The router recommends a reasoning *gear* (LOW, HIGH, MAX), which maps to token budget, temperature and top-p. It is a pure function and **advisory**: Brain-C may accept, override or ignore it. Keeping the router weak is a security property, since a compromised router can waste effort but cannot approve anything.

Rules in priority order: high-risk classes (security, policy, cross-repo refactor) → MAX; a learned sensitivity delta ≥ 0.30 → MAX, ≥ 0.15 → HIGH, < 0.05 → LOW; light tasks under a tight budget → LOW; otherwise HIGH. The decision's `max_tokens` is clamped to the task budget and flagged `budget_risk` if clamped.

The **sensitivity map** is learned from paired runs: run the same task at LOW and MAX, score both (0-1), and store the difference. After a minimum number of pairs (default 3) the mean delta predicts whether MAX is worth its cost.

Code: `code/router.py`, tests in `code/tests/test_router.py`.

## 6.3 Orchestration flow

```mermaid
sequenceDiagram
  participant H as Human
  participant C as Brain-C
  participant R as genius-brain
  participant L as Brain-L
  participant S as StackAlign
  participant G as Ledger
  H->>C: request
  C->>R: TaskEnvelope
  R-->>C: GearDecision (advice)
  C->>G: route_advice
  C->>L: dispatch (accepted/overridden gear)
  loop up to 3 escalations
    L->>S: artifact
    S-->>L: PASS or REJECT + evidence
    L->>G: attempt_outcome
    alt REJECT
      L->>R: escalate
      R-->>L: higher gear
      L->>G: gear_change
    end
  end
  L-->>C: artifact + evidence (or halt)
  C->>G: approval
  C->>H: deliver or return with reasoning
```

*Figure 6.1. One task, end to end. Every transition writes a ledger record.*

## 6.4 The provenance ledger

Every route, attempt, gate result, gear change and approval is an append-only record containing the previous record's hash, so altering any record breaks every later link. Hashing uses canonical JSON (sorted keys, minimal separators, no NaN) so the same record always hashes identically.

```mermaid
flowchart LR
  g[GENESIS 000..0] --> r0[Record 0: prev=GENESIS, sha=H0]
  r0 --> r1[Record 1: prev=H0, sha=H1]
  r1 --> r2[Record 2: prev=H1, sha=H2]
  r2 --> head[(HEAD: H2) anchored externally]
```

*Figure 6.2. Hash chain. Tampering with record 1 changes H1 and breaks record 2's `prev_hash`.*

What to log: route advice, attempt outcome, gear change, gate result and evidence hash, approval and approver, and a summary. What **not** to log: raw prompts or model output (store SHA-256 instead), and secrets. Redaction masks values under sensitive keys (`api_key`, `token`, `secret`, `password`) and `key=value` patterns in text. This is best-effort: it will not catch a bare secret in prose, so add a secret scanner before writes for stronger protection.

Code: `code/ledger.py` (with `verify()`), tests in `code/tests/test_ledger.py`.

## 6.5 Wiring the model

The inference engine is a port (`ModelProvider.complete(prompt, decision) -> (text, tokens)`). `code/llamacpp_provider.py` adapts llama.cpp's OpenAI-compatible endpoint and maps failures to typed errors (timeout, connection, HTTP) so the orchestrator can escalate or halt deterministically. Swapping in KTransformers/SGLang changes only the base URL.

## 6.6 Anchoring

A local chain is tamper-*evident*, not tamper-*proof*: an attacker with write access can rebuild the whole chain. Anchor the head hash somewhere they cannot rewrite (OpenTimestamps, a remote Git commit, a transparency log). Verifying that the current head matches the last anchor closes the gap.
