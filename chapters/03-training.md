# Chapter 3. Training Efficiency: The Three Pillars

You will likely not pre-train a frontier model, but understanding why V3 was affordable explains why it is *runnable*.

## 3.1 FP8 mixed-precision training

V3 validated FP8 matrix multiplication at scale, keeping accumulation and sensitive operations in higher precision [@deepseekv3]. Benefits: lower memory bandwidth and higher tensor-core throughput. The lesson for individuals is indirect: models trained with low-precision awareness tolerate post-training quantization more gracefully, which is exactly what offline deployment relies on.

## 3.2 DualPipe: overlapping computation and communication

Conventional pipeline parallelism leaves devices idle in "bubbles" between forward and backward passes. DualPipe feeds micro-batches from both ends of the pipeline and overlaps compute with communication (including MoE all-to-all), shrinking the bubble.

```mermaid
gantt
  title Conceptual pipeline utilization (not to scale)
  dateFormat X
  axisFormat %s
  section Conventional
  Forward  :0, 4
  Idle bubble :crit, 4, 3
  Backward :7, 4
  section Bidirectional (DualPipe-style)
  Forward + backward interleaved :0, 8
```

*Figure 3.1. Bidirectional scheduling fills idle time (conceptual).*

## 3.3 Cost

V3's reported pre-training used 2.788 million H800 GPU-hours; at an assumed $2/GPU-hour that is about $5.576 million [@deepseekv3]. The lesson is not the dollar figure but that efficiency engineering decides what is feasible at all.

## 3.4 What this means for you

| Training idea | Offline-deployment payoff |
|---|---|
| Sparse MoE | Small active compute; large cold weights |
| MLA | Small KV cache; long contexts on modest RAM |
| FP8-aware training | Better 4-8 bit quantization behavior |
| Overlapped communication | Same principle as overlapping PCIe/CPU work at inference |

## 3.5 The distillation path for small budgets

When fine-tuning a giant model is out of reach, use it as a teacher: (1) define a narrow task and a prompt/environment set; (2) generate trajectories via an API; (3) filter by a *verifiable* outcome (tests, a verifier, ground truth) rather than style; (4) run SFT on a 7B-32B open model while holding out an eval that compares student to teacher; (5) optionally add RL or DPO with the same verifiable reward. Output-token cost scales linearly: 10,000 trajectories of 20,000 tokens is 200M tokens, so price it before you start.
