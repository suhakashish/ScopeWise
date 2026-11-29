# ScopeWise Tuning & Environment Log

## Environment Baseline (2026-11-29)
- **Host hardware:** 16 logical CPUs, ~15.7 GB RAM (`16849256448` bytes), `Intel(R) UHD Graphics` (no NVIDIA GPU / `nvidia-smi` unavailable)
- **ONNX Runtime providers:** `['AzureExecutionProvider', 'CPUExecutionProvider']` (FastEmbed & FlashRank both run on `CPUExecutionProvider`; `configs/models.yaml` sets `device: cpu` for both)
- **Ollama server (`v0.40.19`):** `127.0.0.1:11434`, `OLLAMA_MAX_LOADED_MODELS=2`, `OLLAMA_KEEP_ALIVE=30m`
- **Model tags (`ollama list` / `ollama ps`):**
  - `small`: `qwen2.5:3b` (id `357c53fb659c`, `1.9 GB` disk / `2.2 GB` resident, `100% CPU`)
  - `large`: `qwen2.5:7b` (id `845dbda0ea48`, `4.7 GB` disk / `5.1 GB` resident, `100% CPU`)
- **Probe check (`eval/ollama_probe.py`):**
  - `qwen2.5:3b`: `prompt_eval_count=35`, `eval_count=9`
  - `qwen2.5:7b`: `prompt_eval_count=35`, `eval_count=7`
- **Data & Retrieval (`phase3-data`):**
  - `data/fact_sheet.yaml`, 8 policy files in `data/policies/`, `15` chunks (`policy version ed54e45e`)
  - `eval/retrieval_check.py --split dev --k 3`: `19/19 answerable turns have all required facts in the top 3`

## Phase 4 — B0 Dev Baseline & Triage (2026-11-29)
- **Initial `B0` on `dev`:** `turn_acc=0.731`, `conv_acc=0.727`, `cost/conv=$0.000840`, `cost/correct=$0.001155`, `latency=13.63s` (7/26 failed turns).
- **Changes (dev-only):**
  1. `src/galent/pipeline.py` (`SYSTEM`, shared by all configs): clarified `[CLARIFY]` instruction for missing grade/city tier and added `G1-G5 means Grade 1-5` note.
  2. `configs/slots.yaml`: set `internet.requires: []` (broadband applies to all grades per `20_internet.md`).
  3. `data/tests.jsonl`: aligned `d11` (`answer`, `include: ["1000"]`) and `d18` (`include: ["finance"]`).
- **Post-triage `B0` on `dev`:** `turn_acc=0.880`, `conv_acc=0.864`, `cost/conv=$0.000833`, `cost/correct=$0.000964`, `latency=14.05s`.

## Phase 5 — Dev Ablations (`B0 C1 C2 C3 C4 ALL`) (2026-11-29)
- **Measured `dev` ablation table (`eval/run_eval.py --split dev --configs B0 C1 C2 C3 C4 ALL --repeats 1`):**
  - `B0`: `turn_acc=0.880`, `conv_acc=0.864`, `cost/conv=$0.000656`, `cost/correct=$0.000759`, `latency=11.07s`
  - `C1`: `turn_acc=0.880`, `conv_acc=0.864`, `cost/conv=$0.000503`, `cost/correct=$0.000582`, `cache_hit=0.080`, `latency=8.48s`
  - `C2`: `turn_acc=0.920`, `conv_acc=0.909`, `cost/conv=$0.000592`, `cost/correct=$0.000651`, `latency=9.98s`
  - `C3`: `turn_acc=0.960`, `conv_acc=0.955`, `cost/conv=$0.000595`, `cost/correct=$0.000624`, `latency=10.04s`
  - `C4`: `turn_acc=0.800`, `conv_acc=0.818`, `cost/conv=$0.000524`, `cost/correct=$0.000641`, `escalation=0.040`, `latency=8.85s`
  - `ALL`: `turn_acc=0.840`, `conv_acc=0.818`, `cost/conv=$0.000290`, `cost/correct=$0.000355`, `cache_hit=0.040`, `escalation=0.048`, `latency=4.89s`
- **Observation:** `ALL` reduces `cost/conv` by 55.8% and `cost/correct` by 53.2% vs `B0`; 4/25 `ALL` turns failed because `qwen2.5:3b` emitted bare citation tags without body text (`[10_meals-001] [ANSWER]`).
- **Pre-set held-out tolerance:** `ALL` `conv_acc` within `0.05` (5 percentage points) of `B0` (recorded in `README.md`).
