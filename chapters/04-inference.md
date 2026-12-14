# Chapter 4. Offline Inference: Bandwidth, Quantization, and Hybrid CPU/GPU

## 4.1 The bottleneck is memory bandwidth

Training is compute-bound; single-stream inference is usually bandwidth-bound. Generating one token streams the *active* weights through the processor, so

`tokens/s ≈ memory_bandwidth / bytes_of_active_weights_per_token`

A dense 7B model in FP16 (14 GB) at 10 tokens/s needs about 140 GB/s. For an MoE only the active experts count: 37B active parameters at ~4.5 bits is about 21 GB per token, so a system with 300 GB/s of usable bandwidth has a theoretical ceiling near 14 tokens/s before overheads (*estimate*). This is why the V3-class model on a CPU/GPU workstation lands in single-digit to low-teens tokens/s, not tens.

## 4.2 Quantization sizing

File size ≈ `parameters × bits_per_weight / 8`. Effective bits per weight for GGUF K-quants exceed the nominal figure because of scales and mixed precision.

| Format | Approx. bits/weight | 671B size (*estimate*) | Typical use |
|---|---|---|---|
| FP8 (native) | 8 | ~671 GB | Datacenter |
| Q8_0 | ~8.5 | ~710 GB | Not practical locally |
| Q6_K | ~6.6 | ~550 GB | Very large RAM |
| Q4_K_M | ~4.8 | ~400 GB | Prosumer, 512 GB RAM |
| Q4_0 / 4-bit | ~4.5 | ~375 GB | Workstation, 384-512 GB RAM |
| Q3_K_M | ~3.9 | ~325 GB | Enthusiast |
| Q2_K | ~2.6 | ~220 GB | Experimental, visible quality loss |

For small models the same formula gives: 7B Q4_K_M ≈ 4-4.5 GB, 13B ≈ 8 GB, 32B ≈ 19-20 GB, 70B ≈ 40-43 GB. Add KV cache and runtime overhead when choosing hardware.

## 4.3 Hybrid CPU/GPU inference for MoE

> **Correction to a common description.** Hybrid MoE engines such as KTransformers do not mainly *stream expert weights over PCIe* to the GPU. They keep attention, the shared expert and the router on the GPU and *compute the routed experts on the CPU* using optimized kernels (for example AVX-512 or Intel AMX), exchanging only small activation tensors across PCIe [@ktransformers]. PCIe bandwidth matters far less than CPU memory bandwidth and core count.

```mermaid
flowchart LR
  subgraph GPU[GPU: VRAM ~14 GB+]
    att[MLA attention] --> sh[shared expert] --> rt[router top-8]
    kv[(latent KV cache)]
  end
  subgraph CPU[CPU + DRAM ~400 GB class]
    ex[(routed experts, 4-bit)]
    k[AMX / AVX-512 expert kernels]
    ex --> k
  end
  rt -- activations only --> k
  k -- expert outputs --> att
  note[Bottleneck: CPU DRAM bandwidth and cores]:::n
  classDef n fill:#fff,stroke:#999,stroke-dasharray:3
```

*Figure 4.1. Hybrid MoE inference. Experts compute where their weights live.*

Optional optimization: a configurable number of the most-used experts can be pinned in VRAM (`--kt-num-gpu-experts` style flags) to move work onto the faster device.

## 4.4 Hardware tiers

| Tier | Example | Realistic target |
|---|---|---|
| Consumer ($1.5-3k) | RTX 3060 12 GB / 4090 24 GB, 32-64 GB RAM | 7B-13B fully on GPU; 32B Q4 on 24 GB |
| Prosumer ($5-10k) | 2x 24 GB GPUs or 48 GB card, 128 GB RAM | 70B Q4 with partial offload |
| Workstation ($15k+) | Dual-socket Xeon/EPYC, 512 GB+ DDR5, one GPU | 671B-class MoE at 4-bit, low single-digit to low-teens tok/s |

Throughput figures are workload- and configuration-dependent; benchmark your own machine (Chapter 7).

## 4.5 Software stack and decision flow

| Layer | Options | Note |
|---|---|---|
| Engine | llama.cpp [@llamacpp], vLLM, KTransformers, MLC-LLM | llama.cpp for hybrid and CPU; vLLM for pure GPU |
| Format | GGUF, AWQ [@awq], GPTQ [@gptq] | GGUF is the most flexible for offload |
| Memory | mmap, OS page cache | Lets weights live on NVMe |
| Monitoring | nvidia-smi, htop, ledger telemetry | Track VRAM, RAM, bandwidth |

```mermaid
flowchart TD
  S{Goal?} -->|Understand| R[Read MLA/MoE papers, run a small MoE]
  S -->|Run big model| B{Budget}
  B -->|>15k, 400+ GB RAM| K[KTransformers Q4 hybrid]
  B -->|<5k| D[API for data gen -> distill to 7-32B -> run locally]
  S -->|Fine-tune| F[Generate -> filter by verifier -> SFT 7-32B -> eval vs teacher]
  S -->|Offline agent| A[Small model + StackAlign + memory + ledger]
```

*Figure 4.2. Decision flow for individuals.*

## 4.6 Build guide: llama.cpp in five commands

```bash
git clone https://github.com/ggerganov/llama.cpp && cd llama.cpp
cmake -B build -DGGML_CUDA=ON && cmake --build build --config Release -j
./build/bin/llama-server -m ~/models/model-Q4_K_M.gguf --host 127.0.0.1 --port 8080 -ngl 99 -c 8192
curl http://127.0.0.1:8080/v1/chat/completions -H 'Content-Type: application/json' \
  -d '{"model":"local","messages":[{"role":"user","content":"Hello"}]}'
```

Bind to `127.0.0.1` unless you deliberately want LAN exposure; an unauthenticated model server on `0.0.0.0` is an open door. If the model spills out of VRAM, lower `-ngl`. Test: compare Q4_K_M and Q8_0 on your own prompts before committing to a quant.
