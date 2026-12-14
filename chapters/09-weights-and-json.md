# Chapter 9. Model Weights, Provenance, and JSON in the Pipeline

"Weights" means three different things in this stack. Keeping them separate prevents both confusion and security mistakes.

| Kind | Format | Where it lives | Trust concern |
|---|---|---|---|
| Model weights | GGUF, safetensors | NVMe, mapped by the engine | Which exact model produced this artifact? |
| Router weights | JSON snapshot (sensitivity map) | `genius-brain` state | Corrupt or forged history skews routing |
| Model-emitted "weights" | JSON in generated text | Model output | Untrusted input; must be validated |

Raw neural weights are never JSON: they are billions of dense floats, so they use binary formats. JSON is for configuration, metadata and provenance.

## 9.1 Model weights: pin and prove

Record the SHA-256 of the weights file in the ledger when a session starts, and **verify it against a pinned value before serving**. This proves which model generated each artifact and detects silent substitution or corruption.

```python
from weights_provenance import hash_file, verify_weights
verify_weights("~/models/model-Q4_K_M.gguf", PINNED_SHA256)   # fail closed
ledger.append("session_start", "global", model_sha256=hash_file("~/models/model-Q4_K_M.gguf"))
```

Hash in 1 MiB chunks and expand `~` explicitly (`open()` does not). Prefer **safetensors** over pickle-based `.bin`/`.pt` files: loading pickle can execute arbitrary code, safetensors cannot. Download from the publisher's repository and compare the published checksum.

**Conversion note.** `convert_hf_to_gguf.py` produces full-precision or Q8_0 GGUF (`--outtype f16|bf16|q8_0`). K-quants such as Q4_K_M are produced in a second step with llama.cpp's `llama-quantize`:

```bash
python convert_hf_to_gguf.py /path/to/model --outfile model-f16.gguf --outtype f16
./build/bin/llama-quantize model-f16.gguf model-Q4_K_M.gguf Q4_K_M
```

Record the hash of **both** the source checkpoint and the final GGUF; a quantized file is a different artifact.

## 9.2 Router weights: the sensitivity snapshot

The sensitivity map is stored as JSON and reloaded at startup:

```json
{"min_pairs": 3,
 "entries": {"lang:python|task:refactor#risk:reasoning":
             {"low": [0.55, 0.60, 0.52], "max": [0.90, 0.92, 0.88]}}}
```

`SensitivityMap.from_snapshot` validates that `low` and `max` have equal length and that every score is in [0, 1]; invalid files raise instead of loading. Treat the snapshot as untrusted state: it steers routing advice, so hash it into the ledger when loaded.

## 9.3 Model output: validate, never trust

When a model emits structured JSON (an action with confidence), parse it strictly: exact key set, correct types, ranges enforced, booleans rejected where numbers are required, and a confidence floor. Any deviation is a REJECT with evidence, which feeds the escalation path.

```mermaid
flowchart LR
  o[model text] --> p{parse_action strict}
  p -- ValueError --> r[REJECT + evidence -> router escalates]
  p -- ok --> g[StackAlign gates]
  g --> l[(ledger)]
  w[(weights SHA-256 pinned)] -.-> l
```

*Figure 9.1. Structured output passes a strict parser before any gate runs; weight hashes anchor every record to a specific model.*

Code: `code/weights_provenance.py`, `code/tests/test_weights.py`. Test: tamper with one byte of the weights file and confirm `verify_weights` raises; feed `parse_action` each malformed case and confirm rejection.
