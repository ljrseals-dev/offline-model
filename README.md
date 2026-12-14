<p align="center"><img src="cover/cover.png" alt="Book cover: Individualized Engineering of Large Language Models" width="420"></p>

# Individualized Engineering of Large Language Models
### Hardware-Aware Architecture, Verified Pipelines, and Offline Inference

**Author:** Lewis James Seals Jr. · **Publisher:** LEWIS Seals Publishing L3C · **Edition:** December 2026
**Stack:** ljrseals-dev / reimagined-fiesta / 5-Senses / StackAlign / DualBrain / genius-brain

An open academic book for individuals building offline AI projects. Every chapter pairs theory with an engineering diagram (Mermaid), runnable code in `code/`, and a test.

## Contents
| Ch | Title |
|----|-------|
| 1 | Introduction: the feasibility boundary |
| 2 | Architecture: sparse activation and memory compression |
| 3 | Training efficiency: FP8, DualPipe, cost |
| 4 | Offline inference: bandwidth, quantization, hybrid CPU/GPU |
| 5 | 5-Senses and StackAlign: memory and the execution cage |
| 6 | DualBrain, genius-brain, and the provenance ledger |
| 7 | Build plan, testing, audit, conclusion |
| 8 | Worked example and red-team checklist |
| 9 | Model weights, provenance, and JSON |
| A | Corrections log and repository map |

## Build
```bash
pip install pytest numpy
make test      # run code tests
make book      # needs pandoc (+ xelatex) -> build/book.pdf
```
Diagrams are Mermaid (`diagrams/*.mmd`, also embedded in chapters); GitHub renders them natively.

## Licence
Text: CC BY 4.0. Code in `code/`: MIT. See `LICENSE`.
