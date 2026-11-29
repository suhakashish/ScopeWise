# ScopeWise Phase 1 Audit (`docs/AUDIT.md`)

Comparison of current repository (`phase1-baseline` at `d253654`) against `docs/PROTOTYPE_24H_PLAN.md` (S0 tree, Appendix C, and Appendix D).
Rules: Appendix D overrides Appendix C; the repo's ONNX (`fastembed` + `flashrank`) setup and `pytest.ini` (`pythonpath = src`) win over PyTorch/C.

| File | Present in repo? | Differs from plan? | Action |
|---|---|---|---|
| `.streamlit/config.toml` | No | Missing (Appendix D) | add from D |
| `.gitignore` | Yes | Similar | keep repo |
| `pytest.ini` | Yes | Has `pythonpath = src` | keep repo |
| `requirements.txt` | Yes | Uses ONNX (`fastembed`, `flashrank`, `chromadb`), no `torch` | merge by hand (pin installed versions + `streamlit`, `requests`, `boto3` if needed) |
| `configs/models.yaml` | Yes | Has ONNX `embedder`/`reranker`, `TODO` Ollama tags; add `device: cpu` | merge by hand |
| `configs/models_offline.yaml` | No | Missing (Appendix C) | defer / keep out of Phase 1 |
| `configs/pricing.yaml` | No | Missing (Appendix C; stays TODO until Stage 9) | defer / keep out of Phase 1 |
| `configs/assumptions.yaml` | Yes | All 10 fields `TODO` | keep repo |
| `configs/assumptions_4050.yaml` | No | Missing (Appendix D) | add from D |
| `configs/slots.yaml` | Yes | Exists | keep repo (Phase 3 updates) |
| `data/policies/*.md` | No | Missing (Phase 3) | defer to Phase 3 |
| `data/tests.jsonl` | No | Missing (Phase 3) | defer to Phase 3 |
| `src/galent/__init__.py` | Yes | Empty | keep repo |
| `src/galent/config.py` | Yes | Missing `GALENT_ASSUMPTIONS` hook from D | merge by hand |
| `src/galent/ledger.py` | Yes | Matches plan | keep repo |
| `src/galent/llm.py` | Yes | Uses `urllib.request` for Ollama; no Bedrock yet | keep repo (Phase 2/S9) |
| `src/galent/embed.py` | Yes | ONNX (`fastembed` + `flashrank`) instead of PyTorch | keep repo |
| `src/galent/store.py` | Yes | In-memory `VectorStore` | keep repo |
| `src/galent/ingest.py` | Yes | Hardcodes `watts_key="gpu_watts"` for `embed_ingest` | merge by hand (use `device` watts key) |
| `src/galent/retrieve.py` | Yes | Hardcodes `watts_key="gpu_watts"` for `rerank` | merge by hand (use `device` watts key) |
| `src/galent/grounding.py` | Yes | Matches plan | keep repo |
| `src/galent/memory.py` | Yes | Matches plan (note duplicate class in file, keep working) | keep repo |
| `src/galent/cache.py` | Yes | Matches plan | keep repo |
| `src/galent/pipeline.py` | Yes | Hardcodes `watts_key="gpu_watts"` for `embed_query` | merge by hand (use `device` watts key) |
| `src/galent/factory.py` | Yes | Matches plan | keep repo |
| `src/galent/evalkit.py` | Yes | Matches plan | keep repo |
| `src/galent/router.py` | Yes | Repo module for cascade | keep repo |
| `src/galent/receipt.py` | Yes | Repo module for receipts | keep repo |
| `src/galent/autopilot.py` | No | Stretch module (Appendix C) | defer |
| `eval/run_eval.py` | Yes | Differs from Appendix D (`--configs`, `runs/summary_<split>.json`) | add from D (overwrite with D) |
| `eval/retrieval_check.py` | No | Missing (Appendix D) | add from D |
| `eval/export_results.py` | No | Missing (Appendix D) | add from D |
| `eval/stage_breakdown.py` | Yes | Repo version exists | keep repo |
| `eval/smoke.py` | No | Phase 2 | defer to Phase 2 |
| `eval/peek.py` | No | Appendix C | defer |
| `eval/scale_curve.py` | No | Appendix C | defer |
| `eval/receipt.py` | No | Appendix C (repo has `src/galent/receipt.py`) | defer |
| `app/preview.py` | No | Missing (Appendix D) | add from D |
| `app/streamlit_app.py` | No | Missing (Appendix D) | add from D (check Streamlit 1.67.0 kwargs) |
| `app/landing/index.html` | No | Missing (Appendix D) | add from D |
| `tests/test_*.py` (11 files, 38 tests) | Yes | Repo unit tests (vs 13 in plan) | keep repo + add `device` watts-key test |
