# ScopeWise (Galent HR Assistant)

Cost-engineered multi-turn RAG HR reimbursement assistant (Galent PS 01, Code Red 2026).

## Pre-Set Held-Out Protocol & Accuracy Tolerance
- **Pre-set accuracy tolerance (frozen prior to held-out):** `ALL` conversation accuracy must stay within **5 percentage points (`0.05`)** of `B0` on the held-out split (`--split heldout --confirm-heldout --configs B0 ALL --repeats 3`), with no further tuning after `frozen-configs` is tagged.
- **Cost method (Method A):** Both `small` (`qwen2.5:3b`) and `large` (`qwen2.5:7b`) run locally on Ollama; ONNX embeddings (`BAAI/bge-small-en-v1.5`) and reranking (`ms-marco-MiniLM-L-12-v2`) run on `CPUExecutionProvider`. All costs use `configs/assumptions.yaml` + ingestion & infra amortization.

## Setup & Commands
```powershell
.\.venv\Scripts\Activate.ps1
python -m pytest -q
python eval/run_eval.py --split dev --configs B0 C1 C2 C3 C4 ALL --repeats 1
python eval/run_eval.py --split heldout --confirm-heldout --configs B0 ALL --repeats 3
streamlit run app/streamlit_app.py
```
