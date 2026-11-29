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
