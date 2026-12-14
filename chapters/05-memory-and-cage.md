# Chapter 5. 5-Senses and StackAlign: Memory and the Execution Cage

## 5.1 Why memory comes first

A stateless model cannot accumulate project knowledge or tell a verified fact from its own hallucination. Bolting a vector database on does not fix this: retrieval is by similarity, so a stored hallucination is retrieved as readily as a truth. 5-Senses instead stores **claims with truth status and evidence**, using two complementary mechanisms.

## 5.2 Hopfield episodic memory

A Hopfield network [@hopfield1982] stores bipolar patterns as attractors via the Hebbian rule `W = Σ p pᵀ` (zero diagonal) and recovers a stored pattern from a noisy cue by iterating `s ← sign(W s)`. Capacity is about 0.138·N patterns for N units, so use it as a **coarse associative index** over hashed or bucketized episode summaries, not as a text store. If recall fails to converge to a stored pattern, fall through to structured search.

Code: `code/hopfield_memory.py`. Test: store three patterns, flip 20% of bits in one, assert exact recovery.

## 5.3 Expert-system fact memory

Facts have a lifecycle: `OBSERVED → CANDIDATE → VALIDATED → APPROVED`, with `REJECTED` terminal. Only VALIDATED and APPROVED facts may be used as context; CANDIDATE facts are hypotheses; REJECTED facts are never retrievable. Storage is SQLite with FTS5 for search. Evidence is a JSON array of `{source, timestamp, hash}`.

```mermaid
stateDiagram-v2
  [*] --> OBSERVED
  OBSERVED --> CANDIDATE: proposed as hypothesis
  CANDIDATE --> VALIDATED: StackAlign gate PASS
  CANDIDATE --> REJECTED: gate REJECT
  VALIDATED --> APPROVED: human approval (Brain-C)
  VALIDATED --> REJECTED: new contrary evidence
  APPROVED --> [*]
  REJECTED --> [*]
```

*Figure 5.1. Truth-status lifecycle.*

Code: `code/expert_memory.py`. Boundary test: insert a CANDIDATE fact, query with a VALIDATED minimum, assert it is excluded; promote it and assert it appears.

## 5.4 The memory port

Both stores sit behind one `KnowledgeMemory` protocol (`put`, `get`, `query_facts`, `record_episode`, `recall_episode`), so storage can change without touching the orchestrator (hexagonal architecture).

## 5.5 StackAlign: the cage

Model-generated code is untrusted. StackAlign gives three layers:

1. **Host gate**: a fail-closed command allowlist with audit logging.
2. **MicroVM**: execution in Firecracker, BRICKS-64 or a similar VM with no network and a read-only root.
3. **Verification gates**: criterion-driven checks (syntax, forbidden patterns, type check, unit tests) returning PASS, REJECT or RETRY with evidence.

```mermaid
flowchart LR
  cmd[generated command/artifact] --> G{Host gate: allowlist?}
  G -- no --> X[REJECT, log]
  G -- yes --> VM[microVM: no network, RO root]
  VM --> V{Verification gates}
  V -- PASS --> P[mark VALIDATED]
  V -- RETRY --> cmd
  V -- REJECT --> X
  G & VM & V --> L[(ledger)]
```

*Figure 5.2. StackAlign execution path. Every transition fails closed.*

### Hardening notes (important)

* Parse commands into **argv arrays**; never `eval` or re-split strings. Match the executable by exact name, not by substring.
* Allowlisting `python3` is allowlisting arbitrary code, which is why the microVM, not the allowlist, is the real boundary.
* A `grep` for `os.system|eval(` is a tripwire, not a defense; it is trivially bypassed (`getattr`, `__import__`). Treat it as a cheap early reject and rely on isolation.
* Timeouts and resource limits are part of failing closed: a gate that cannot finish is a REJECT.

Code: `code/stackalign_gate.py`. Red-team it: try path tricks, quoting, `python3 -c` payloads, fork bombs, and write down what holds.
