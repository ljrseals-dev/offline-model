# Chapter 2. Architecture: Sparse Activation and Memory Compression

## 2.1 The computational economics of MoE

DeepSeek-V3 has 671 billion total parameters but activates 37 billion per token, about 5.5% [@deepseekv3]. A rule of thumb for training-style forward-plus-backward cost is roughly 6 FLOPs per active parameter per token, which gives about 222 GFLOPs per token for 37B active parameters, in line with the commonly cited figure near 250 GFLOPs. A 405B dense model costs roughly 2,430 GFLOPs per token by the same rule, about ten times more.

The engineering consequence is the starting point for every offline decision:

> **Disk footprint and memory capacity are set by total parameters. Compute per token is set by active parameters.**

An MoE therefore has a huge, cold weight store and a small, hot working set. That asymmetry is what makes CPU/GPU hybrid inference possible.

## 2.2 Multi-head Latent Attention (MLA)

The KV cache is the other memory bottleneck. Standard multi-head attention caches full keys and values per head, so the cache grows with `layers x heads x head_dim x sequence_length`. MLA jointly compresses keys and values into a low-rank latent vector `c_KV`, caches only that, and reconstructs per-head K and V on demand [@deepseekv2]. DeepSeek reports roughly a 93% KV-cache reduction relative to its dense predecessor, which is what makes long contexts viable in limited memory.

```mermaid
flowchart LR
  subgraph MHA[Standard MHA]
    h1[hidden state] --> k1[K per head] --> c1[(cache: K,V full)]
    h1 --> v1[V per head] --> c1
  end
  subgraph MLA[Multi-head Latent Attention]
    h2[hidden state] --> dn[down-project W_DKV] --> lat[(cache: latent c_KV, small)]
    lat --> up[up-project W_UK, W_UV on demand] --> att[attention]
  end
```

*Figure 2.1. MHA caches full K/V; MLA caches a compressed latent and expands it when needed.*

## 2.3 DeepSeekMoE: fine-grained experts with a shared expert

DeepSeekMoE uses many small routed experts (256 in V3) plus one always-on shared expert, selecting the top 8 routed experts per token. That is 9 of 257 expert networks, about 3.5% of expert capacity per token. Fine-grained experts specialize more sharply; the shared expert absorbs common knowledge so routed experts need not duplicate it.

```mermaid
flowchart TD
  x[token hidden state] --> g[router: gate scores]
  x --> s[shared expert: always active]
  g --> top[top-8 of 256 routed experts]
  top --> e1[E_a] & e2[E_b] & e3[E_k]
  s & e1 & e2 & e3 --> w[weighted sum]
  w --> y[output]
```

*Figure 2.2. Routing in DeepSeekMoE. Only the selected experts run.*

**Design rule for individuals:** expert weights dominate storage but a token touches few of them. Keep the hot, dense parts (attention, shared expert, router) on the fastest memory and let routed experts live where capacity is cheap.
