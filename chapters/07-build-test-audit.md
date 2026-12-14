# Chapter 7. Build Plan, Testing, Audit, and Conclusion

## 7.1 Build order

```mermaid
flowchart LR
  p1[Week 1 Engine: llama.cpp + provider] --> p2[Week 2 Memory: SQLite + Hopfield]
  p2 --> p3[Week 3 Cage: gate audit mode + 3 verification gates]
  p3 --> p4[Week 4 Orchestration: router + ledger + approval CLI]
  p4 --> p5[Week 5+ Hardening: red team, benchmarks, anchoring]
```

*Figure 7.1. Build sequence. Each phase has an exit test.*

| Phase | Exit test |
|---|---|
| Engine | `/v1/chat/completions` returns coherent text; tokens/s recorded |
| Memory | CANDIDATE fact invisible to VALIDATED-only query; Hopfield recovers 20%-corrupted pattern |
| Cage | Disallowed command rejected; gate in audit mode logs a week of attempts |
| Orchestration | Scripted fail→escalate→pass run yields a complete, verifiable chain |
| Hardening | Tampering is detected; anchor matches head |

## 7.2 Failure injection

A system that has never failed is one you do not understand. Inject: (1) kill the model server mid-request, expect a typed timeout/connection error and an escalation or halt; (2) generate code with a syntax error, expect REJECT with evidence; (3) generate a forbidden pattern, expect REJECT; (4) flip a character in one ledger record, expect `verify()` to fail at that index; (5) make Brain-C reject, expect a ledger record and a halted task.

## 7.3 Performance baseline

Measure before optimizing: generation tokens/s, time to first token, gate latency, end-to-end task time, VRAM/RAM. If GPU utilization is high and speed is low you are compute-bound; if both are low you are bandwidth-bound or waiting on the CPU or disk. Flash attention helps prefill. A persistent microVM that resets state beats cold-booting per command when gate latency dominates.

## 7.4 Quarterly audit

Read the ledger for patterns: repeated failures at one gear, escalations that never succeed (model too small?), approvals missing gate evidence (someone bypassed the cage), and token-spend spikes (loop or injection). Fix routing or gates, then re-run the red-team set.

## 7.5 Conclusion

Large-model engineering is a spectrum, and individuals can occupy a surprising amount of it. You can understand why sparse activation, latent attention and low-precision training make a frontier model cheap enough to exist; you can run or distill its descendants on hardware you own; and, most importantly, you can wrap them in memory with truth status, an execution cage, advisory routing, and a tamper-evident ledger so that you *trust what runs*.

What remains out of reach is equally clear: pre-training frontier models and matching datacenter throughput. The honest position is to choose the right point on the cost-capability curve and build systems that state their constraints. The offline AI project of 2026 does not need 671 billion parameters. It needs to understand why such a model works, borrow its efficiency patterns, and deploy something smaller, faster, and fully under its owner's control.

---

# Appendix A. Corrections Log and Repository Map

## A.1 Corrections from earlier drafts

| Earlier statement | Correction |
|---|---|
| Q4 of a 671B model is "~1/4 of FP8, ~170 GB" | 4-bit is half of 8-bit: roughly 335-400 GB depending on format. The 382 GB DRAM configuration in the literature is consistent with this, not with 170 GB. |
| Q8 ≈ 671 GB | Q8_0 is ~8.5 bits/weight ≈ 710 GB; 671 GB is native FP8. |
| Routed experts are "streamed over PCIe" to the GPU | Hybrid engines compute routed experts on the CPU and move activations, not weights. |
| Router top-K can be prefetched early | Routing depends on each layer's hidden state, so prefetch is limited. |
| Llama server bound to `0.0.0.0` | Default to `127.0.0.1`. |
| Gate allowlist via substring match | Use exact argv[0] matching; treat `grep` patterns as tripwires only. |

## A.2 Repository map

| Path | Role |
|---|---|
| `chapters/` | Book text with embedded Mermaid figures |
| `diagrams/` | Standalone `.mmd` sources |
| `code/hopfield_memory.py`, `expert_memory.py` | 5-Senses memory |
| `code/stackalign_gate.py` | Fail-closed host gate |
| `code/router.py`, `ledger.py` | genius-brain routing and provenance |
| `code/llamacpp_provider.py` | Inference port adapter |
| `code/weights_provenance.py` | Weight hashing, strict JSON validation |
| `code/tests/` | pytest suite |
| Related repos | ljrseals-dev/5-Senses, StackAlign, reimagined-fiesta |
