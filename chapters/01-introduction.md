# Chapter 1. Introduction: The Feasibility Boundary of Individualized LLM Engineering

How many GPUs does it take to train a frontier language model? For DeepSeek-V3 the answer was 2,048 NVIDIA H800s [@deepseekv3]. That is far beyond an individual budget, yet the engineering philosophy behind it, trading architectural innovation for computational efficiency, opens a different door. You do not need to train such a model. You can understand it, borrow its patterns, and run something smaller entirely on hardware you own.

This book is about that shift. It does not teach pre-training a 671-billion-parameter model. It answers three questions that matter to anyone building an offline AI project:

1. Why can a modern Mixture-of-Experts (MoE) design cut compute dramatically while keeping capability?
2. How do training-side techniques (FP8, DualPipe, Multi-head Latent Attention) shape how friendly a model is to local hardware?
3. What are the real bottlenecks, and the safe engineering pathways, when an individual runs and *trusts* such systems at home?

The third question is why the book has two halves. Part I (Chapters 2-4) is model and hardware engineering. Part II (Chapters 5-7) is system engineering: a memory layer (5-Senses), an execution cage (StackAlign), a cognitive split with advisory routing (DualBrain and genius-brain), and a tamper-evident ledger. A local model that generates code is only useful if you can verify what it did.

## 1.1 What is feasible, and what is not

| Activity | Individual feasibility |
|---|---|
| Understanding MoE, MLA, FP8 | Fully feasible |
| Fine-tuning 7B-32B models (LoRA/SFT) | Feasible on one 24 GB GPU |
| Running a 671B MoE at 4-bit with CPU/GPU hybrid | Feasible at low throughput on workstation hardware |
| Building an auditable offline agent | Fully feasible |
| Pre-training a frontier model | Not feasible |
| Datacenter-level serving throughput | Not feasible |

## 1.2 System overview

```mermaid
flowchart TD
  A[Human request] --> B[Brain-C: policy, risk class, approval]
  B --> C[genius-brain: advisory gear router]
  C --> B
  B --> D[Brain-L: generate candidates]
  D <--> M[(5-Senses memory: facts + episodes)]
  D --> E[StackAlign: microVM + gates]
  E -- REJECT + evidence --> C
  E -- PASS + evidence --> B
  D --> I[Local inference engine: llama.cpp / KTransformers]
  B & C & E --> L[(Provenance ledger: SHA-256 hash chain)]
  B --> H[Human approval and delivery]
```

*Figure 1.1. The end-to-end offline pipeline. The inference engine is a replaceable port; the memory, cage, routing and ledger are the durable architecture.*

## 1.3 How to read this book

Each chapter ends with a build guide and a test. Code lives in `code/` and is exercised by `make test`. Where this edition corrects figures from earlier drafts, the change is recorded in Appendix A. Numbers marked *estimate* are derived from formulas shown in the text, not benchmarks.
