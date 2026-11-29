# ScopeWise (Galent HR Assistant): 24-Hour Prototype Build Plan, v2 (2 people, local-first, visuals-first)

**Project:** cost-efficient, multi-turn RAG HR assistant (Galent PS 01, Code Red 2026, Startup Track, team *cache hit*)
**Version:** v2, 28 Nov 2026 · **Team:** 2 people (Person A, Person B) · **Goal:** a *working, measured, good-looking* prototype in 24 hours
**Companion file:** `TEAM_STAGES_PLAYBOOK.md` (stage-by-stage tasks for A and B, handoffs, definitions of done). This file is the *what and why*; the playbook is the *who and when*.

---

## 00. What changed from v1 (read this first)

| # | Change | Why |
|---|---|---|
| 1 | **Amazon Bedrock is removed from the critical path.** Both model tiers run on **Ollama** (small model and large model, both local). Bedrock becomes optional **Stage 9**, done last, only if everything else is saved. | Bedrock access, quotas, IAM and pricing lookups cost hours. The code already supports Bedrock, so re-enabling later is a config change, not a rewrite. |
| 2 | **Visuals are first-class.** New: a redesigned Streamlit app (dark theme, KPI cards, per-stage cost chart, **B0 vs ALL compare mode**, results tab, architecture tab) and a **landing page** (single HTML file) for the demo video. | The team will submit mostly screenshots and a video. Judges see pixels before they read tables. |
| 3 | **Preview mode** (`GALENT_PREVIEW=1`). The UI runs with stand-in models and fake numbers, so Person A can build and polish the UI from hour 0 without waiting for Ollama, real configs or real policies. | Removes the biggest serial dependency between the two people. |
| 4 | **Results export** (`eval/export_results.py`). The landing page and the Results tab read real numbers from `runs/`. Until a number is measured, the page shows "pending". | Keeps the "no invented numbers" rule even in marketing visuals. |
| 5 | Stages re-cut into **S0 to S9** with two parallel lanes, explicit handoff files and sync points (see the playbook). | Both people work at the same time, with no shared files. |
| 6 | The original code (Appendix C) is **unchanged and still valid**. New and replacement files are in **Appendix D**. Where D and C disagree, **D wins**. | The 13 tests still apply. |

---

## 0. TL;DR

By hour 24 you will have:
1. A **landing page** (`app/landing/index.html`) for the video and a **chat app** (Streamlit) answering reimbursement questions from your own policy documents, with multi-turn memory.
2. A **live cost panel** per turn and per conversation, and a **compare mode** that sends one message to the baseline (B0) and the optimized stack (ALL) side by side.
3. A baseline (B0) and an optimized stack (ALL) that run the *same code*, differing only in config flags.
4. A measured comparison on **dev** and **held-out** sets: accuracy, cost per conversation, cost per correct resolution, cache hit rate, escalation rate, latency, with repeats.
5. A per-stage cost breakdown, a scalability table, a reproducibility receipt, and 8 screenshots plus a 60-90 second video.

**What was tested before this file** (sandbox, stand-in models): 13 unit and integration tests pass; three deliberately broken safeguards were caught; helper scripts ran on stand-in output.

**What was NOT tested** (you are the first): real Ollama, real embedding and reranker models, the Streamlit v2 app with real data (it *was* run in preview mode in a sandbox through all demo prompts, compare mode and all tabs, with no exceptions), the landing page in a real browser (its script parses; layout and animation are unseen), the default thresholds, and any accuracy or savings figure. **None exist yet.**

---

## 1. Ground rules (read once, obey always)

1. **No invented numbers.** Watts, electricity rate, hardware life, scale assumptions and model tags are `TODO` in `configs/`. The code raises an error until you fill them. Never "fill in something reasonable."
2. **Results are only what the harness prints.** Before measuring, every claim is a *target*. After measuring, report exactly what the table says, bad news included.
3. **Preview mode is for layout only.** Anything shown in preview mode carries a red PREVIEW ribbon. **Never screenshot, record or put in a deck anything from preview mode.**
4. **Landing page and Results tab read numbers only from `runs/summary_*.json`.** No hand-typed percentages, ever.
5. **The held-out set is looked at once.** Tune on dev only. Held-out needs `--confirm-heldout`.
6. **Same code path.** B0 and ALL differ only in `Cfg` flags.
7. **Say what "large" means.** With Bedrock off, the "large model" is a bigger **local** model. Both tiers cost electricity plus hardware amortization (Method A). Never call it "hosted" and never imply a cloud price. Savings therefore come from fewer model seconds and fewer model calls, not from a cheaper per-token price.
8. **If Bedrock is added later (Stage 9)**, it is a separately labelled experiment (section 3.3). Never mix its numbers with local numbers.
9. **Do not claim** compliance, certifications, integrations you did not build, or market sizes you cannot source. Say "privacy-aware by design", nothing stronger.
10. **No personal contact details on any public visual** (the Round 1 deck has phone numbers; keep them out of the landing page and video).

---

## 2. Scope

| In the 24-hour prototype | Left out (stretch or roadmap) |
|---|---|
| RAG: embeddings, vector search, **reranking** (always on in the baseline) | Chroma or any managed vector DB (same interface, 1h swap) |
| Multi-turn with slot memory (grade, city tier) and rule-based clarifying questions | FastAPI, Docker, CI, multi-tenancy, second HR domain |
| Per-stage cost ledger plus ingestion and infrastructure allocation | LiteLLM, Langfuse, RouteLLM, LLMLingua, Ragas |
| Four optimizations: slot-gated semantic cache, adaptive retrieval and conditional rerank, history compression with rule-based clarify, cascade routing (small local model first, larger local model on failure) | Presidio and NLI-based Policy Doctor |
| Minimal PII redaction before any model call | Red-team suite |
| Evaluation: dev/held-out, repeats, ablation table | Statistical tests (report counts) |
| **Streamlit v2 UI, compare mode, results tab, architecture tab** | Slack/Teams adapters |
| **Landing page + screenshot set + demo video** | Real HR-system integration (out of scope in the brief) |
| Stage 9 (last, optional): Amazon Bedrock as the large tier | Anything needing AWS before Stage 9 |

**Brief deliverables map:** prototype → Streamlit app · per-query cost breakdown → ledger CSV, `stage_breakdown.py`, live panel · measured savings vs baseline → `run_eval.py` table and Results tab · optimization write-up → ablation table plus `TUNING_LOG.md` · quality report → accuracy, latency, repeat spread, clarification behavior, redaction test.

---

## 3. Local-only model strategy (Bedrock off)

### 3.1 The two tiers
| Tier | Backend | Role | Choose by |
|---|---|---|---|
| `small` | Ollama | first attempt in the cascade (C4/ALL) | a 1B-4B Q4 model that follows the `[ANSWER]/[CLARIFY]/[REFUSE]` format |
| `large` | Ollama | every turn in B0; escalation target in C4/ALL | a 7B-8B Q4 model that fits your 8 GB GPU (check `nvidia-smi`, unverified) |

Test two candidates for each on dev; keep whichever follows the format best. Record the exact tags in `TUNING_LOG.md`.

### 3.2 Local-only gotchas (not yet tested, check on day one)
- **Model swapping:** on 8 GB VRAM, Ollama may unload one model to load the other. The first call after a swap is slow and its seconds are billed in the ledger. That is honest cost, but it distorts latency. Mitigations: set `OLLAMA_MAX_LOADED_MODELS=2` and `OLLAMA_KEEP_ALIVE=30m` if both fit; otherwise run B0 and ALL in separate passes (as `run_eval.py` already does) and say so in the README.
- **Warm-up:** send one dummy call to each tier before a timed run or a video take.
- **Cost story:** B0 pays the large model every turn; ALL pays the small model or nothing. The saving is real compute and electricity, labelled Method A. Add a **Method B sensitivity** only after Stage 9 gives you an official list price.
- **`pricing.yaml` can stay `TODO`** while both tiers are `ollama`: the ledger prices only `bedrock` rows. Do not fill it with guesses.

### 3.3 Stage 9: re-enable Bedrock (last, optional)
Do this only after S8 is frozen and tagged. Steps are in the playbook. The rule: it is a **new, separately labelled experiment** (`runs/hosted-*`), run with the **already frozen** thresholds and tolerance, with no tuning. State openly that this is a second look at the held-out data with a different large model. Keep the local results as the headline.

---

## 4. Team split (summary; full detail in the playbook)

> **Update (4 people):** Person A is split into **A1 (Knowledge: facts, policies, tests, retrieval checks)** and **A2 (Visuals: Streamlit, landing page, capture, README)**. The RTX 5060 owner (**B**) joins in the evening; the leader (**L**, RTX 4050 laptop) does light setup and dev-wiring meanwhile. The two-column table below is the original split; `TEAM_STAGES_PLAYBOOK.md` is the current, authoritative 4-lane version. Headline numbers come from **one machine only** (the B laptop), see playbook section 2.

| | **Person A: Data, UI, Story** | **Person B: Engine and Evaluation** |
|---|---|---|
| Owns | `data/`, `configs/slots.yaml`, `app/` (Streamlit v2, landing page, preview), README, screenshots, video, deck numbers | `src/galent/`, `eval/`, `configs/models.yaml`, `assumptions.yaml`, `tests/`, `runs/` |
| Machine | any laptop (preview mode needs no GPU) | the RTX 5060 laptop with Ollama |
| Watch for | tests that disagree with policies; fake numbers in visuals | tuning on held-out |

**The interface between you (do not change without telling the other):**
- `Pipeline.turn(conv, text) -> TurnResult(text, behavior, tier, cache_hit, cost_usd, latency_s, chunk_ids)`
- `pipeline.L.rows`: ledger rows with the fields in `ledger.FIELDS`
- `runs/summary_{dev,heldout}.json`, written by `run_eval.py` (Appendix D)
- `app/landing/results.json`, written by `eval/export_results.py`

Git protocol: edit only your own files; branches `a/ui-data` and `b/engine`; `git pull --rebase` before every push; merge to `main` at each sync; never force-push; tag `frozen-configs` before held-out.

---

## 5. The 24-hour clock

| Hours | Stage | A (data, UI, story) | B (engine, eval) | Done when |
|---|---|---|---|---|
| H0-1 | **S0 Kickoff** | repo, copy files, preview mode running | Ollama, venv, models pulled | `pytest` green (13 passed); `GALENT_PREVIEW=1 streamlit run app/streamlit_app.py` shows the new UI |
| H1-4 | **S1 Foundations** | fact sheet, policies, slots | fill configs, first real model calls | `smoke.py` prints real answers and costs |
| H4-7 | **S2 Retrieval and tests** | 30-40 test conversations | real ingest, `peek.py` checks | right chunk in top 3; tests file has 30+ |
| H7-10 | **S3 Baseline B0 + UI on real data** | UI wired to real B0, polish | B0 on dev, fix prompt and tags | dev results saved for B0 |
| H10-15 | **S4 Optimizations + landing page** | landing page, error analysis, hand-test cache traps | C1-C4, ALL on dev | ablation table on dev |
| **H15** | **CHECKPOINT** | | | B0 vs ALL on dev exists. Behind? Apply cut order (section 14). |
| H15-17 | **S5 Freeze and held-out** | write tolerance in README first | tag, held-out run, 3 repeats | held-out table saved |
| H17-20 | **S6 Evidence + visuals from real data** | README results, Results tab check, landing page live numbers | stage breakdown, scale curve, receipt, export | all artifacts in `runs/`; Results tab shows real numbers |
| H20-22 | **S7 Capture** | 8 screenshots, video recording and edit | offline fallback, golden run, support A | assets in `assets/` |
| H22-24 | **S8 Freeze and submit** | rehearse pitch | final `pytest`, tag, package | submitted, laptop charged, backup ready |
| after S8 | **S9 Bedrock (optional)** | | hosted experiment | separate, labelled results |

Rest: **A rests H9-H13** (data done, B tuning, UI polish can wait); **B rests H17-H21** (A runs capture). Always keep one person on the critical path.

**Pre-work advantage:** the event rules allow building before the finale. S0 to S2 and the whole UI and landing page can be done days earlier.

---

## 6. Prerequisites (do before H0 if you can)

**Both:** Git, a GitHub repo, Python **3.11 or newer**.

**Person B's laptop:** Ollama installed; pull one small and one larger model (`ollama pull <tag>`, `ollama list`); `nvidia-smi` to confirm VRAM; embedding and reranker models downloaded once while online (the first run does it).

**Person A's laptop:** Python and the repo. A modern browser for the landing page. A screen recorder (OBS, or the OS built-in) and a simple video editor.

**No AWS setup is needed until Stage 9.**

---

## 7. Stages (summary; the playbook has the full task lists)

### S0 Kickoff (H0-1, both)
B creates the repo exactly as laid out below, copying each file from **Appendix C** (unchanged) and **Appendix D** (new and replacement files; D wins). An AI coding assistant can do it: give it this file and use prompt B.4, extended with "then apply Appendix D".

```
galent-mvp/
  .streamlit/  config.toml                                  (D)
  configs/    models.yaml(D)  models_offline.yaml  pricing.yaml  assumptions.yaml  assumptions_4050.yaml(D)  slots.yaml
  data/       policies/*.md   tests.jsonl
  src/galent/ __init__ config(D) ledger llm embed store ingest retrieve grounding memory cache pipeline factory evalkit autopilot
  eval/       run_eval(D) smoke peek retrieval_check(D) scale_curve stage_breakdown receipt export_results(D)
  app/        streamlit_app.py(D)  preview.py(D)  landing/index.html(D)
  assets/     (screenshots, video)
  tests/      conftest.py  test_core.py
  requirements.txt  pytest.ini  .gitignore
```
```bash
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest -q                # expect: 13 passed
GALENT_PREVIEW=1 streamlit run app/streamlit_app.py     # PowerShell: $env:GALENT_PREVIEW="1"; streamlit run app/streamlit_app.py
```
**Done when:** `13 passed` on both laptops and A sees the new UI in preview mode.

### S1 Foundations (H1-H4, parallel)
**B:** fill `configs/models.yaml` (two Ollama tags), `assumptions.yaml` (section 10), run `python eval/smoke.py`, confirm token counts are non-zero in the ledger (Ollama `prompt_eval_count`/`eval_count`).
**A:** `data/fact_sheet.yaml` first, then generate 8-10 policy documents from it (prompt B.2), proofread against the fact sheet, update `configs/slots.yaml`. Target 10+ pages with tables, exceptions, overlapping sections.
**Done when:** `smoke.py` runs on real models; fact sheet and policies agree.

### S2 Retrieval and tests (H4-H7)
**B:** `python eval/peek.py` on ~10 questions: right chunk in the top 3, else fix chunking, wording or the embedder.
**A:** `data/tests.jsonl`, 30-40 conversations (mix in the v1 table: single-turn 8-10, multi-turn slots 6-8, out-of-scope 3-4, grievance 2-3, cache-trap pairs 3-4, paraphrases 3-4, ambiguous 2-3). Split ~70% dev / ~30% held-out **by topic**. Every expected fact checkable against the fact sheet.

### S3 Baseline B0 + UI on real data (H7-H10)
**B:** `python eval/run_eval.py --split dev --configs B0 --repeats 1`; fix the `[TAG]` format first, then retrieval, then bad tests. B0 stays fair: 8 chunks, rerank always, top 5 sent, full history, large model every turn, no cache, redaction on.
**A:** run the Streamlit v2 app on real B0 (no preview), fix layout and wording, review B's failures with B: bad test, bad policy text, or engine problem.
**Sync (H10):** `TUNING_LOG.md` holds every prompt or threshold change.

### S4 Optimizations + landing page (H10-H15)
**B:** one optimization at a time: `python eval/run_eval.py --split dev --configs B0 C1 C2 C3 C4 ALL --repeats 1`. Tune only `Cfg` values on dev; log each change. If escalation is high, fix the **prompt**, not the checker.
**A:** build the landing page (Appendix D, `app/landing/index.html`), hand-test the cache traps in compare mode, write the 3-5 bullet error analysis.
**CHECKPOINT (H15):** B0 vs ALL on dev with a filled ablation table. If ALL is not cheaper at similar accuracy, that is a finding: report it and look at which stage dominates cost.

### S5 Freeze and held-out (H15-H17)
A writes the accuracy tolerance in the README **before** the run and commits it. B tags `frozen-configs` and runs once:
```bash
python eval/run_eval.py --split heldout --confirm-heldout --configs B0 ALL --repeats 3
```
No further tuning. If ALL misses the tolerance, report it as *unproven* and show the best dev ablation that held accuracy. Report counts ("9 of 10 vs 10 of 10"), never "significant".

### S6 Evidence + visuals from real data (H17-H20)
```bash
python eval/stage_breakdown.py runs/B0-heldout-r0.csv runs/ALL-heldout-r0.csv
python eval/scale_curve.py     runs/B0-heldout-r0.csv runs/ALL-heldout-r0.csv
python eval/receipt.py
python eval/export_results.py            # writes app/landing/results.json
```
A checks the Results tab and the landing page show real numbers and nothing hand-typed; writes the README results section.

### S7 Capture (H20-H22)
Screenshots and video, from **real mode only** (section 8.5 and 8.6). B tests the offline fallback and does one clean golden run.

### S8 Freeze and submit (H22-H24)
Final `python -m pytest -q`; `git tag demo-golden`; no code changes after. Rehearse the pitch twice. Check the submission requirements on the event page.

### S9 Bedrock (optional, last)
Playbook section "S9". Summary: fill `models.yaml` large tier with Bedrock id and region, fill `pricing.yaml` from the official page, set an AWS Budget alert, set `--max-hosted-calls`, run on **dev first**, label everything `hosted-*`.

---

## 8. Visual and frontend spec

### 8.1 Design language (match the Round 1 deck so the story feels continuous)
- Dark UI: background `#0b0b0f`, surface `#15151c`, text `#f3f3f5`, muted `#9a9aa6`.
- Accent red `#e53935` (LLM cost, headline), amber `#f59e0b` (retrieval), purple `#8b5cf6` (guard and memory), green `#22c55e` (savings only).
- System font stack, generous spacing, rounded 14px cards, one accent per screen.
- Cost is always shown as **USD with six decimals** and a stage chart; never as a bare "cheap".
- Color is never the only signal: every chip has text.

### 8.2 Streamlit v2 screens (Appendix D has the code)
| Screen | What it shows |
|---|---|
| **Live demo** | chat transcript; KPI cards (this turn, conversation total, answered by, latency); per-stage cost bar colored by group; cited chunk ids; cache hit badge |
| **Compare mode** (sidebar toggle) | one message sent to B0 and ALL; two transcripts side by side; per-turn "ALL vs B0" cost delta; cumulative cost lines |
| **Results** | reads `runs/summary_heldout.json` (or dev, clearly labelled); B0 vs ALL cards; full ablation table; cost and accuracy bars; stage breakdown from ledger CSVs |
| **How it works** | pipeline diagram and the four levers |
| Sidebar | pipeline picker, compare toggle, one-click demo prompts (the 4-turn script), new conversation, reset all, model tags |

### 8.3 Landing page (single file `app/landing/index.html`, no build step, no CDN)
Sections: hero with animated chat demo; "the bill you see vs the cost you pay"; how a question moves through the system; four cost levers; **proof** (numbers loaded from `results.json`, "pending" until measured); privacy-aware and honest limits; team. Serve it with `python -m http.server 8000 -d app/landing` so the page can fetch `results.json`.

### 8.4 Screenshot shot list (real mode only, 1920x1080 browser window, zoom 100%)
1. Landing hero  2. Landing "four levers"  3. Landing proof section with real numbers  4. Live demo turn 1 (rule-based clarify, 0 model calls)  5. Turn 2 (local model, cited, stage chart)  6. Turn 3 (cache hit)  7. Compare mode, B0 vs ALL, same question  8. Results tab with the held-out table. Optional: How it works tab, stage-breakdown chart.

### 8.5 Video storyboard (60-90 s, screen recording with voice-over)
| Time | Shot | Say |
|---|---|---|
| 0-8 s | landing hero | "HR bots hide what a conversation really costs. ScopeWise measures every stage." |
| 8-20 s | landing animated demo | "Four turns: a rule asks for grade and city, zero model calls." |
| 20-45 s | live app, turns 1-4 (section 12 script) | point at the cost bar each turn; show the cache hit and the Grade 5 miss |
| 45-60 s | compare mode | "Same question, same code, baseline versus optimized." |
| 60-80 s | Results tab | state the tolerance, show counts and spreads, say what is measured and what is not |
| 80-90 s | landing footer | team and what is next |
Record in real mode after a warm-up call. Do two takes. Keep a silent version as a backup.

### 8.6 Visual QA checklist (A runs it before every capture)
- No PREVIEW ribbon, no `TODO` text on screen.
- Every number on screen traces to `runs/` or the live ledger.
- Window width at least 1400 px so compare mode does not wrap.
- Phone numbers, emails and API keys absent from all visuals.

---

## 9. Stretch menu (only after the S5 held-out run is saved)

| Item | Effort | Notes |
|---|---|---|
| Stage 9 Bedrock | 1-2h | see section 3.3 and the playbook |
| Cost Autopilot | ~1h | code in `autopilot.py`; pick `tol` first; long run on local models |
| Policy Doctor | 2-3h | flags are candidates for human review, never verdicts; plant 5 conflicts and report how many were found |
| Presidio PII | 1-2h | measure on your own test messages; apply to B0 and ALL equally |
| Chroma swap | 1h | keep the `VectorStore` interface |
| Red-team set | 1-2h | 20 attacks; report attack success and false-block rates |
| Visual polish | 1h | dark/light toggle on the landing page, favicon, OG image |

---

## 10. Cost model and where each TODO comes from

**Cost per conversation** = sum of ledger rows for that conversation **+ ingestion share** (`ingest_total / ingest_amortize_convs`) **+ infrastructure share** (`monthly_infra_usd / (employees × convs_per_employee_month)`).

| Stage | How it is costed (Method A) |
|---|---|
| Small and large local models, embeddings, rerank | `watts × seconds / 3.6e6 × kwh_price` **+** `hw_price / (hw_life_hours × 3600 × utilization) × seconds` |
| Vector search, cache lookup, memory update, guard | same formula with `cpu_watts` |
| Cache hit | not free: it pays for the query embedding and the lookup |
| Rule-based clarify | pays only guard and memory rows |
| Bedrock (Stage 9 only) | API token counts × official list price; credits never lower the reported cost |

**Filling `assumptions.yaml` (state each in the README):**
- `gpu_watts`: measure while generating (`nvidia-smi --query-gpu=power.draw --format=csv -l 1`) or use the rated figure and say which.
- `cpu_watts`: estimate or measure; say which.
- `kwh_price_usd`, `hw_price_usd`, `hw_life_hours`, `utilization`: your assumptions, written down, identical for B0 and ALL.
- `employees`, `convs_per_employee_month`, `ingest_amortize_convs`: a labelled scenario ("a 500-person company...").
- `monthly_infra_usd`: `0` if everything runs on the laptop (say so).

**Headline metric:** `cost per correct resolution` = total cost of all conversations ÷ conversations answered fully correctly, shown beside cost per conversation and accuracy, never alone. (Human-handoff cost is omitted; list it as a limitation.)

---

## 11. Evaluation protocol

- **Dev** for tuning; **held-out** for one final look (`--confirm-heldout`).
- **Repeats:** 3 on held-out; mean ± spread doubles as a reliability measure.
- **Per-turn correct** = right behavior + all required facts + no forbidden text. **Conversation correct** = all turns correct.
- **Accuracy tolerance** written before the held-out run.
- **"Quality maintained" covers:** accuracy, repeat spread, latency, clarification behavior, minimal PII redaction test. Say plainly that security is minimal in the prototype.
- **Cache savings depend on repeat rate**, which is a property of your test set. Say so.

---

## 12. Demo script and pitch checklist

**Scripted demo (4 turns, adapt to your policies, use only prompts verified on dev):**
1. "What's my daily meal limit?" → rule-based clarify, **no model call**.
2. "Grade 3, Tier 1." → small local model, cited answer; point at the cost bar.
3. A close paraphrase of an earlier question → **cache hit**, near-zero cost.
4. "Same question, but I'm Grade 5." → different slot signature → **cache miss**, correct different answer.

**Pitch:** 20-second opening ("the problem is not the chatbot, it is not knowing what a conversation really costs"); live cost panel; compare mode; held-out table with the pre-set tolerance; stage breakdown; scalability table and its limitation. Be ready for: *Why is your baseline fair? How did you cost local compute? Why is the "large" model local? How do you know accuracy held? What breaks the cache? Did you tune on held-out?*

**Offline fallback:** `GALENT_MODELS=configs/models_offline.yaml` (with both tiers local, the main config already is offline, so this is a spare for a different model pair). Pre-download every model, close other GPU programs, plug in power, record a backup video.

---

## 13. Troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| `Fill in ... (still TODO)` | A config value is unfilled. Intended. Fill it from your own measurement or source. |
| `Connection refused` to Ollama | `ollama serve`; check `OLLAMA_HOST`. |
| First call after switching tier is very slow | Ollama is swapping models. Warm both; see section 3.2. |
| Token counts are 0 in the ledger | Print the raw Ollama response once; field names may differ by version. |
| GPU out of memory | Smaller or more quantized tag; models load once (`embed.py`). |
| Model ignores `[TAG]` format | Add 1-2 short examples to `SYSTEM`, identical for all configs. |
| Cascade escalates almost always | Inspect `grounded()` failures (missing citation, number not in excerpts). Fix the prompt. |
| Wrong cache hit | Slot signature must include every detail that changes the answer; raise `cache_thr`. |
| Held-out run refuses to start | Add `--confirm-heldout` only when configs are frozen. |
| Streamlit shows a red PREVIEW ribbon | `GALENT_PREVIEW=1` is set. Unset it before capture. |
| Landing page shows "pending" | `runs/summary_*.json` missing: run `run_eval.py` then `export_results.py`; serve with `http.server`, not by double-clicking the file. |
| Results tab empty | No `runs/summary_*.json` yet. |
| A test fails after you edit policies | Update expected facts in `tests.jsonl` from the fact sheet. |

---

## 14. Risks and the order of cuts

If behind at the **H15 checkpoint**, cut in this order; **never cut** the ledger, the B0-vs-ALL comparison, the held-out run, the live cost panel, or the screenshots:
1. Stage 9 and all stretch items.
2. Landing page animation (keep the static sections).
3. Streamlit "How it works" tab and the stage-breakdown chart in the Results tab.
4. C2 (adaptive retrieval): smallest saving, most accuracy risk.
5. C3 compression (keep the rule-based clarify).
6. The scalability table (keep the stage breakdown).

| Risk | Mitigation |
|---|---|
| Small model too weak | try another tag; the cascade escalates to the larger local model |
| Both models cannot co-reside in 8 GB | see 3.2; run B0 and ALL in separate passes |
| Tests contradict policies | fact sheet is the truth; fix tests before tuning |
| Tuning on held-out by accident | flag, `TUNING_LOG.md`, two people watching |
| UI looks great but numbers are fake | ground rule 3, ribbon, visual QA checklist 8.6 |
| No time for held-out | report dev clearly labelled as dev |
| Laptop failure at the demo | backup video, screenshots, results on a slide |

---

## 15. What is verified, and what is not

**Verified (sandbox, stand-in models):** the Appendix C code parses, 13 tests pass, three deliberate bugs were caught, helper scripts run.
**Not verified:** Ollama response handling on your machine; real embedder and reranker; the Streamlit v2 app with real models and real results (preview mode was smoke-tested only); the landing page layout and its `results.json` loading in a browser; `export_results.py` and the new `summary_*.json` writer end to end; default thresholds, prompt wording, any accuracy or savings figure; library versions (run `pip freeze > requirements.lock` once it all works); event dates (confirm on the organizers' page).

---

## Appendix A: Command cheat sheet

```bash
python -m pytest -q                                             # tests, no real models needed
python eval/smoke.py                                            # first real-model check
python eval/peek.py "question one" "question two"               # inspect retrieval
python eval/run_eval.py --split dev --configs B0 ALL --repeats 1
python eval/run_eval.py --split heldout --confirm-heldout --configs B0 ALL --repeats 3
python eval/stage_breakdown.py runs/B0-heldout-r0.csv runs/ALL-heldout-r0.csv
python eval/scale_curve.py runs/B0-heldout-r0.csv runs/ALL-heldout-r0.csv
python eval/receipt.py
streamlit run app/streamlit_app.py
```
If imports fail when running scripts, run them from the repo root, as shown.

---

## Appendix B: Templates and prompts

### B.1 Fact sheet template (`data/fact_sheet.yaml`)
```yaml
company: Northwind Ltd (fictional)
grades: [1, 2, 3, 4, 5]
city_tiers: [1, 2, 3]
facts:
  - id: meal_cap_g1_3_t1
    statement: "Daily meal allowance for Grades 1-3 in Tier 1 cities is 800 rupees."
    value: 800
  - id: claim_deadline
    statement: "Claims must be submitted within 30 days of the expense date."
    value: 30
  - id: finance_approval_threshold
    statement: "Claims above 5000 rupees also need finance approval."
    value: 5000
exceptions:
  - "Client dinners above 3000 rupees need prior manager approval."
not_covered:        # topics for refusal tests
  - maternity leave
  - stock options
handoff_topics:     # topics for human-handoff tests
  - grievance about a rejected claim
```

### B.2 Prompt to generate policy documents (give to any AI, then proofread)
> Using ONLY the attached `fact_sheet.yaml`, write 8-10 short HR reimbursement policy documents in Markdown for a fictional company. Use `#` for the document title and `##` for sections. Include tables for grade-and-tier limits, exceptions, and a few sections that overlap or cross-reference each other. Every number must come from the fact sheet; do not invent any. Put each document in its own file with a short lowercase filename. Do not mention any topic listed under `not_covered`. End with a list of every fact used and in which file.

### B.3 Prompt to draft tests (then check every expectation by hand)
> From `fact_sheet.yaml`, draft test conversations as JSON Lines using this schema: `{"id","split","turns":[{"user","expect":{"behavior","include":[],"exclude":[]}}]}`. `behavior` is one of `answer`, `clarify`, `refuse`, `handoff`. Make 8 single-turn numeric questions, 6 multi-turn conversations that start without the grade or city tier and then supply it, 4 out-of-scope questions (refuse), 3 grievance questions (handoff), 4 pairs of identical questions with different grades (include the different expected figures), and 4 paraphrase pairs. Mark about 70% `dev` and 30% held-out, and make sure held-out questions are about different facts than dev questions.

### B.4 Prompt for an AI coding assistant
> Read this plan file fully. Create every file in Appendix C at its stated path with the exact contents. Then run `python -m pytest -q` and report the result. Do not change any file or add dependencies. Do not invent values for `TODO` fields. Stop after that and wait for my next instruction.

---


> Appendix C is unchanged from v1 and still valid. Apply Appendix D on top (D wins). Bedrock code in `llm.py` stays; it is simply unused until Stage 9.

## Appendix C: Complete code (tested with stand-in models)

All files below were run as shown. Copy them to the stated paths without edits, then fill the `TODO` values in `configs/`.

### `requirements.txt`

```text
numpy
pyyaml
requests
boto3
sentence-transformers
streamlit
pytest
```

### `pytest.ini`

```ini
[pytest]
testpaths = tests
```

### `.gitignore`

```text
.venv/
__pycache__/
runs/
*.pyc
.env
```

### `configs/models.yaml`

```yaml
# Fill every TODO from your own setup. Nothing runs on guessed values.
tiers:
  small:                       # local model served by Ollama
    backend: ollama
    id: TODO_OLLAMA_MODEL_TAG  # run `ollama list` and copy a tag you pulled
    max_tokens: 400
  large:                       # hosted model on Amazon Bedrock
    backend: bedrock
    id: TODO_BEDROCK_MODEL_ID  # copy from the Bedrock console (model access must be enabled)
    region: TODO_AWS_REGION
    max_tokens: 500
embedder:
  name: BAAI/bge-small-en-v1.5          # default to test; compare 1-2 alternatives on recall@k
reranker:
  name: cross-encoder/ms-marco-MiniLM-L-6-v2
```

### `configs/models_offline.yaml`

```yaml
# Offline fallback: both tiers run locally on Ollama (no internet needed).
# Use  GALENT_MODELS=configs/models_offline.yaml  (PowerShell: $env:GALENT_MODELS="configs/models_offline.yaml")
# WARNING: never mix offline-mode numbers into your headline results; "large" here is just a bigger local model.
tiers:
  small:
    backend: ollama
    id: TODO_SMALL_OLLAMA_TAG
    max_tokens: 400
  large:
    backend: ollama
    id: TODO_BIGGER_OLLAMA_TAG    # the largest model your GPU/RAM can run acceptably
    max_tokens: 500
embedder:
  name: BAAI/bge-small-en-v1.5
reranker:
  name: cross-encoder/ms-marco-MiniLM-L-6-v2
```

### `configs/pricing.yaml`

```yaml
# USD per 1,000,000 tokens, on-demand LIST price (never your credit-discounted bill).
# Copy from the official Bedrock pricing page for your model and region.
hosted:
  TODO_BEDROCK_MODEL_ID:       # must equal tiers.large.id in models.yaml
    in: TODO
    out: TODO
    source: TODO               # URL of the pricing page
    checked: TODO              # date you checked it
usd_per_inr: TODO              # state the rate you used
```

### `configs/assumptions.yaml`

```yaml
# Every value here is an assumption YOU choose and state openly in the deck.
gpu_watts: TODO                # measured or rated draw while the GPU is busy
cpu_watts: TODO                # draw for CPU-only work
kwh_price_usd: TODO            # electricity price per kWh in USD
hw_price_usd: TODO             # laptop price in USD
hw_life_hours: TODO            # assumed useful life in hours
utilization: TODO              # fraction of life hours the machine is busy (0-1)
employees: TODO                # assumed company size for the scale scenario
convs_per_employee_month: TODO # assumed HR-bot conversations per employee per month
monthly_infra_usd: TODO        # assumed hosting cost per month (0 if purely local, state it)
ingest_amortize_convs: TODO    # conversations over which one-time ingestion cost is spread
```

### `configs/slots.yaml`

```yaml
# Example for the fictional company in the seed policies. Align with YOUR fact sheet.
slots:
  grade:
    patterns: ['grade\s*[-:]?\s*(\d+)', '\bg(\d)\b']
    ask: "Which grade are you (for example Grade 3)?"
  city_tier:
    patterns: ['tier\s*[-:]?\s*(\d)']
    ask: "Which city tier is it (Tier 1, 2 or 3)?"
categories:
  meals:    {keywords: [meal, food, lunch, dinner, breakfast, per diem], requires: [grade, city_tier]}
  internet: {keywords: [internet, broadband, wifi, wi-fi], requires: [grade]}
  claims:   {keywords: [submit, deadline, receipt, approval, reimburse], requires: []}
```

### `src/galent/__init__.py`

```python
# (empty file)
```

### `src/galent/config.py`

```python
"""Loads YAML configs. Any value still marked TODO raises a clear error when used."""
import os
import pathlib
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
_cache, _override = {}, {}


def override(name, data):
    """Used by tests to inject fixtures. Never use in real runs."""
    _override[name] = data
    _cache.pop(name, None)


def clear_overrides():
    _override.clear()
    _cache.clear()


def load(name):
    if name in _override:
        return _override[name]
    if name not in _cache:
        path = ROOT / "configs" / f"{name}.yaml"
        if name == "models" and os.environ.get("GALENT_MODELS"):
            path = pathlib.Path(os.environ["GALENT_MODELS"])  # offline fallback file
        _cache[name] = yaml.safe_load(path.read_text(encoding="utf-8"))
    return _cache[name]


def require(value, where):
    """Fail loudly if a placeholder was never filled in."""
    if value is None or (isinstance(value, str) and value.strip().upper().startswith("TODO")):
        raise RuntimeError(f"Fill in {where} (still TODO) before running.")
    return value
```

### `src/galent/ledger.py`

```python
"""Cost ledger: the single source of truth. Every number in a report is a sum of these rows."""
import csv
import time
from contextlib import contextmanager
from . import config

FIELDS = ["run_id", "config", "conv_id", "turn_id", "stage", "backend", "model",
          "in_tokens", "out_tokens", "seconds", "cost_usd", "cost_method", "cache_hit", "note"]


class Ledger:
    def __init__(self, run_id, cfg_name, max_hosted_calls=None):
        self.run_id, self.cfg_name = run_id, cfg_name
        self.rows = []
        self.ctx = {"conv_id": "", "turn_id": 0}
        self.max_hosted_calls, self.hosted_calls = max_hosted_calls, 0

    def set_ctx(self, conv_id, turn_id):
        self.ctx = {"conv_id": conv_id, "turn_id": turn_id}

    # ---- cost methods -------------------------------------------------
    @staticmethod
    def local_cost(seconds, watts_key="gpu_watts"):
        """Method A: electricity + hardware amortization for locally run stages."""
        a = config.load("assumptions")
        watts = config.require(a[watts_key], f"assumptions.yaml:{watts_key}")
        kwh = config.require(a["kwh_price_usd"], "assumptions.yaml:kwh_price_usd")
        hw = config.require(a["hw_price_usd"], "assumptions.yaml:hw_price_usd")
        life = config.require(a["hw_life_hours"], "assumptions.yaml:hw_life_hours")
        util = config.require(a["utilization"], "assumptions.yaml:utilization")
        return watts * seconds / 3.6e6 * kwh + hw / (life * 3600 * util) * seconds

    @staticmethod
    def hosted_cost(model, in_tok, out_tok):
        """Tokens returned by the API x official on-demand list price."""
        p = config.load("pricing")["hosted"].get(model)
        if p is None:
            raise RuntimeError(f"No price for {model} in pricing.yaml")
        pin = config.require(p["in"], f"pricing.yaml:{model}.in")
        pout = config.require(p["out"], f"pricing.yaml:{model}.out")
        return (in_tok * pin + out_tok * pout) / 1e6

    def check_cap(self):
        """Call before every hosted request so a runaway loop cannot drain credits."""
        if self.max_hosted_calls is not None and self.hosted_calls >= self.max_hosted_calls:
            raise RuntimeError(f"Hosted call cap reached ({self.max_hosted_calls}). Raise it on purpose.")
        self.hosted_calls += 1

    # ---- logging ------------------------------------------------------
    def log(self, stage, backend, model="", in_tok=0, out_tok=0, seconds=0.0,
            cache_hit=False, note="", watts_key="gpu_watts"):
        if backend == "bedrock":
            cost, method = self.hosted_cost(model, in_tok, out_tok), "list_price"
        else:
            cost, method = self.local_cost(seconds, watts_key), "local_amortized"
        self.rows.append(dict(run_id=self.run_id, config=self.cfg_name, **self.ctx, stage=stage,
                              backend=backend, model=model, in_tokens=in_tok, out_tokens=out_tok,
                              seconds=round(seconds, 5), cost_usd=cost, cost_method=method,
                              cache_hit=cache_hit, note=note))

    @contextmanager
    def timed(self, stage, backend="local", model="", watts_key="gpu_watts", **kw):
        """Time a block and log it. The block may fill `box` (e.g. box['cache_hit'] = True)."""
        t, box = time.perf_counter(), {}
        yield box
        self.log(stage, backend, model, seconds=time.perf_counter() - t,
                 watts_key=watts_key, **{**kw, **box})

    def total(self, since=0):
        return sum(r["cost_usd"] for r in self.rows[since:])

    def save(self, path):
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(self.rows)
```

### `src/galent/llm.py`

```python
"""One function for every model call. Logging happens here, so no call can escape the ledger."""
import os
import time
import requests
from . import config

FAKE = None  # tests set this to a callable(tier, system, messages) -> (text, in_tok, out_tok)
_bedrock_clients = {}


def _ollama(model_id, system, messages, max_tokens):
    host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
    msgs = [{"role": "system", "content": system}] + messages
    r = requests.post(f"{host}/api/chat", timeout=300, json={
        "model": model_id, "messages": msgs, "stream": False,
        "options": {"temperature": 0, "num_predict": max_tokens}})
    r.raise_for_status()
    j = r.json()
    return j["message"]["content"], j.get("prompt_eval_count", 0), j.get("eval_count", 0), ""


def _bedrock(model_id, region, system, messages, max_tokens):
    import boto3
    from botocore.exceptions import ClientError
    if region not in _bedrock_clients:
        _bedrock_clients[region] = boto3.client("bedrock-runtime", region_name=region)
    body = [{"role": m["role"], "content": [{"text": m["content"]}]} for m in messages]
    for attempt in range(6):
        try:
            r = _bedrock_clients[region].converse(
                modelId=model_id, system=[{"text": system}], messages=body,
                inferenceConfig={"maxTokens": max_tokens, "temperature": 0})
            usage = r["usage"]  # token counts come from the API, never from our own estimate
            note = f"retries={attempt}" if attempt else ""
            return r["output"]["message"]["content"][0]["text"], usage["inputTokens"], usage["outputTokens"], note
        except ClientError as e:
            if e.response["Error"]["Code"] in ("ThrottlingException", "ServiceUnavailableException") and attempt < 5:
                time.sleep(2 ** attempt)
                continue
            raise


def llm(system, messages, tier, ledger, stage="llm_generate"):
    """messages: [{'role': 'user'|'assistant', 'content': str}] ending with a user message."""
    cfg = config.load("models")["tiers"][tier]
    backend = config.require(cfg["backend"], f"models.yaml:tiers.{tier}.backend")
    model = config.require(cfg["id"], f"models.yaml:tiers.{tier}.id")
    t0, note = time.perf_counter(), ""
    if FAKE is not None:
        text, i, o = FAKE(tier, system, messages)
    elif backend == "ollama":
        text, i, o, note = _ollama(model, system, messages, cfg["max_tokens"])
    elif backend == "bedrock":
        ledger.check_cap()
        region = config.require(cfg["region"], f"models.yaml:tiers.{tier}.region")
        text, i, o, note = _bedrock(model, region, system, messages, cfg["max_tokens"])
    else:
        raise ValueError(f"Unknown backend {backend}")
    ledger.log(stage, backend, model, i, o, time.perf_counter() - t0, note=note, watts_key="gpu_watts")
    return text
```

### `src/galent/embed.py`

```python
"""Embedding model and reranker, loaded once and shared (important on an 8 GB GPU)."""
import hashlib
import os
import re
import numpy as np
from . import config

_EMB = _RER = None
FAKE_DIM = 256


def _tokens(s):
    return re.findall(r"\w+", s.lower())


def _hash_vec(text):
    """Test-only stand-in embedding: hashed bag of words. Never used in real runs."""
    v = np.zeros(FAKE_DIM, dtype="float32")
    for t in _tokens(text):
        v[int(hashlib.md5(t.encode()).hexdigest(), 16) % FAKE_DIM] += 1.0
    n = np.linalg.norm(v)
    return v / n if n else v


class Embedder:
    def __init__(self):
        self.fake = os.environ.get("GALENT_FAKE_MODELS") == "1"
        if not self.fake:
            from sentence_transformers import SentenceTransformer
            name = config.require(config.load("models")["embedder"]["name"], "models.yaml:embedder.name")
            self.model = SentenceTransformer(name)

    def encode(self, texts):
        if self.fake:
            return np.array([_hash_vec(t) for t in texts], dtype="float32")
        return self.model.encode(texts, normalize_embeddings=True, convert_to_numpy=True).astype("float32")


class Reranker:
    def __init__(self):
        self.fake = os.environ.get("GALENT_FAKE_MODELS") == "1"
        if not self.fake:
            from sentence_transformers import CrossEncoder
            name = config.require(config.load("models")["reranker"]["name"], "models.yaml:reranker.name")
            self.model = CrossEncoder(name)

    def score(self, query, docs):
        if self.fake:
            q = set(_tokens(query))
            return [len(q & set(_tokens(d))) / (len(q) or 1) for d in docs]
        return [float(s) for s in self.model.predict([(query, d) for d in docs])]


def get_embedder():
    global _EMB
    if _EMB is None:
        _EMB = Embedder()
    return _EMB


def get_reranker():
    global _RER
    if _RER is None:
        _RER = Reranker()
    return _RER
```

### `src/galent/store.py`

```python
"""Tiny in-memory vector store (cosine similarity on normalized vectors).
Interface is deliberately minimal so Chroma can replace it later without touching the pipeline."""
import numpy as np


class VectorStore:
    def __init__(self):
        self.vecs, self.meta = None, []

    def add(self, vecs, metas):
        self.vecs = vecs if self.vecs is None else np.vstack([self.vecs, vecs])
        self.meta.extend(metas)

    def search(self, qvec, k):
        sims = self.vecs @ qvec
        idx = np.argsort(-sims)[:k]
        return [(float(sims[i]), self.meta[i]) for i in idx]
```

### `src/galent/ingest.py`

```python
"""Chunk markdown policies, embed them, build the index. Ingestion cost is logged once."""
import hashlib
import re
from pathlib import Path
from .store import VectorStore


def chunk_markdown(text, doc, max_words=140):
    doc_id = re.sub(r"[^a-z0-9_]+", "_", doc.lower()).strip("_")
    sections, title, buf = [], doc, []
    for line in text.splitlines():
        if line.startswith("#"):
            if buf:
                sections.append((title, "\n".join(buf)))
            title, buf = line.lstrip("#").strip(), []
        else:
            buf.append(line)
    if buf:
        sections.append((title, "\n".join(buf)))
    chunks, n = [], 0
    for title, body in sections:
        paras = [p for p in body.split("\n\n") if p.strip()]
        cur, words = [], 0
        for para in paras + [None]:
            if para is None or (cur and words + len(para.split()) > max_words):
                if cur:
                    n += 1
                    chunks.append({"id": f"{doc_id}-{n:03d}", "doc": doc, "section": title,
                                   "text": f"{title}: " + "\n".join(cur)})
                cur, words = [], 0
            if para is not None:
                cur.append("\n".join(l.strip() for l in para.splitlines()))
                words += len(para.split())
    return chunks


def build_index(policy_dir, emb, ledger):
    ledger.set_ctx("ingest", 0)
    chunks, blob = [], []
    for p in sorted(Path(policy_dir).glob("*.md")):
        text = p.read_text(encoding="utf-8")
        blob.append(text)
        chunks += chunk_markdown(text, p.stem)
    if not chunks:
        raise RuntimeError(f"No policy chunks found in {policy_dir}")
    version = hashlib.sha1("".join(blob).encode()).hexdigest()[:8]  # changes when any policy changes
    with ledger.timed("embed_ingest", watts_key="gpu_watts"):
        vecs = emb.encode([c["text"] for c in chunks])
    store = VectorStore()
    with ledger.timed("vector_index", watts_key="cpu_watts"):
        store.add(vecs, chunks)
    return store, version
```

### `src/galent/retrieve.py`

```python
"""Vector search with optional adaptive-k and conditional rerank."""


def search_and_rank(qvec, qtext, store, reranker, ledger, cfg):
    with ledger.timed("vector_search", watts_key="cpu_watts"):
        hits = store.search(qvec, cfg.k)
    top = hits[0][0] if hits else 0.0
    confident = top >= cfg.sim_floor
    if cfg.adaptive_k and confident:
        hits = hits[:cfg.k_small]                       # fewer chunks when the match is clear
    margin_small = len(hits) > 1 and (hits[0][0] - hits[1][0]) < cfg.margin_floor
    do_rerank = cfg.rerank == "always" or (not confident) or margin_small
    chunks = [dict(m, score=s) for s, m in hits]
    if do_rerank and chunks:
        with ledger.timed("rerank", watts_key="gpu_watts"):
            scores = reranker.score(qtext, [c["text"] for c in chunks])
        chunks = [c for _, c in sorted(zip(scores, chunks), key=lambda x: -x[0])]
    return chunks[:cfg.n_keep], do_rerank
```

### `src/galent/grounding.py`

```python
"""Parse the reply tag and check that an answer is supported by the retrieved excerpts."""
import re

TAG = re.compile(r"\s*\[(ANSWER|CLARIFY|REFUSE|HANDOFF)\]\s*(.*)", re.S)
CITE = re.compile(r"\[([a-z0-9_]+-\d{3})\]")


def parse_tag(text):
    m = TAG.match(text or "")
    if m:
        return m.group(1).lower(), m.group(2).strip()
    return "answer", (text or "").strip()      # untagged is treated as an answer and must pass grounding


def norm(s):
    s = re.sub(r"(?<=\d),(?=\d)", "", s)       # 1,000 -> 1000
    return s.lower().replace("\u20b9", "")


def numbers(s):
    return set(re.findall(r"\d+(?:\.\d+)?", norm(CITE.sub("", s))))


def grounded(text, chunks, allowed_text=""):
    """True if every citation is a retrieved chunk and every number appears in the excerpts
    (or in what the user said)."""
    ids = {c["id"] for c in chunks}
    cites = set(CITE.findall(text))
    if not cites or not cites <= ids:
        return False
    support = numbers(" ".join(c["text"] for c in chunks)) | numbers(allowed_text)
    return numbers(text) <= support
```

### `src/galent/memory.py`

```python
"""Conversation memory: structured slots (grade, city tier...) plus recent turns."""
import re
from . import config


class Conversation:
    def __init__(self, conv_id):
        self.id, self.turns, self.slots, self.category = conv_id, [], {}, None
        self.cfg = config.load("slots")

    def update_slots(self, msg):
        low = msg.lower()
        for name, spec in self.cfg["slots"].items():
            for pat in spec["patterns"]:
                m = re.search(pat, low)
                if m:
                    self.slots[name] = m.group(1)
        for cat, spec in self.cfg["categories"].items():
            if any(k in low for k in spec["keywords"]):
                self.category = cat
                break

    def required(self):
        return self.cfg["categories"][self.category]["requires"] if self.category else []

    def missing(self):
        return [s for s in self.required() if s not in self.slots]

    def clarify_text(self):
        return " ".join(self.cfg["slots"][s]["ask"] for s in self.missing())

    def signature(self):
        """Cache key part: category plus the slot values that change the answer."""
        return (self.category,) + tuple(self.slots.get(s) for s in self.required())

    def known_facts(self):
        return ", ".join(f"{k}={v}" for k, v in self.slots.items())

    def add(self, role, content):
        self.turns.append({"role": role, "content": content})

    def history(self, compress, last_pairs=2):
        return list(self.turns[-2 * last_pairs:] if compress else self.turns)
```

### `src/galent/cache.py`

```python
"""Semantic cache gated by slot signature and policy version, so a Grade 5 question can never
get a Grade 3 answer and an edited policy invalidates old answers."""
import numpy as np


class SemanticCache:
    def __init__(self):
        self.items = []

    def lookup(self, qvec, sig, version, thr):
        best, best_s = None, thr
        for it in self.items:
            if it["sig"] != sig or it["version"] != version:
                continue
            s = float(np.dot(it["vec"], qvec))
            if s >= best_s:
                best, best_s = it, s
        return best

    def store(self, qvec, sig, version, text, ids):
        self.items.append({"vec": qvec, "sig": sig, "version": version, "text": text, "ids": ids})
```

### `src/galent/pipeline.py`

```python
"""One conversation turn. The baseline and the optimized stack run this SAME code;
only the Cfg flags differ, so the comparison is fair."""
import re
import time
from dataclasses import dataclass, field, replace
from .cache import SemanticCache
from .grounding import grounded, parse_tag
from .llm import llm
from .retrieve import search_and_rank

SYSTEM = """You are an HR reimbursement assistant for Northwind Ltd, a fictional company.
Answer ONLY from the policy excerpts provided. Start your reply with exactly one tag:
[ANSWER]  answer concisely and cite every fact with the excerpt id in square brackets, e.g. [meals-001].
[CLARIFY] ask ONE short question when a needed detail (such as grade or city tier) is missing.
[REFUSE]  say the policy excerpts do not cover it. Never guess.
[HANDOFF] for grievances, harassment or disputes about a rejected claim, tell the user to contact HR.
You explain policy. You never approve or reject a claim."""

REDACT = [(re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), "[PAN]"),
          (re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b"), "[ID_NUMBER]"),
          (re.compile(r"\b\d{10}\b"), "[PHONE]"),
          (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "[EMAIL]")]


def redact(text):
    for pat, tag in REDACT:
        text = pat.sub(tag, text)
    return text


@dataclass(frozen=True)
class Cfg:
    name: str
    k: int = 8                  # chunks fetched
    n_keep: int = 5             # chunks sent to the model
    adaptive_k: bool = False
    k_small: int = 3
    sim_floor: float = 0.55     # TUNE ON DEV: "confident" first-stage similarity
    rerank: str = "always"      # always | conditional
    margin_floor: float = 0.05  # TUNE ON DEV
    use_cache: bool = False
    cache_thr: float = 0.92     # TUNE ON DEV
    det_clarify: bool = False   # rule-based clarifying question (no LLM call)
    compress: bool = False      # slots + last 2 turns instead of full history
    cascade: bool = False       # small model first, escalate if not grounded


B0 = Cfg("B0")
CONFIGS = {
    "B0": B0,
    "C1": replace(B0, name="C1", use_cache=True),
    "C2": replace(B0, name="C2", adaptive_k=True, rerank="conditional"),
    "C3": replace(B0, name="C3", compress=True, det_clarify=True),
    "C4": replace(B0, name="C4", cascade=True),
}
CONFIGS["ALL"] = replace(B0, name="ALL", use_cache=True, adaptive_k=True, rerank="conditional",
                         compress=True, det_clarify=True, cascade=True)


@dataclass
class TurnResult:
    text: str
    behavior: str
    tier: str
    cache_hit: bool
    cost_usd: float
    latency_s: float
    chunk_ids: list = field(default_factory=list)


class Pipeline:
    def __init__(self, cfg, store, version, emb, reranker, ledger):
        self.cfg, self.store, self.version = cfg, store, version
        self.emb, self.rer, self.L = emb, reranker, ledger
        self.cache = SemanticCache()

    @staticmethod
    def _query(msg, conv):
        cat = conv.category
        return f"{cat}: {msg}" if cat and cat not in msg.lower() else msg

    def _finish(self, conv, msg, behavior, text, n0, t0, tier, cache_hit=False, ids=()):
        conv.add("user", msg)                    # redacted text only, never the raw message
        conv.add("assistant", text)
        return TurnResult(text, behavior, tier, cache_hit, self.L.total(n0),
                          time.perf_counter() - t0, list(ids))

    def turn(self, conv, user_msg):
        L, cfg = self.L, self.cfg
        L.set_ctx(conv.id, len(conv.turns) // 2)
        n0, t0 = len(L.rows), time.perf_counter()
        with L.timed("guard_in", watts_key="cpu_watts"):
            msg = redact(user_msg)
        with L.timed("memory_update", watts_key="cpu_watts"):
            conv.update_slots(msg)
        if cfg.det_clarify and conv.missing():
            return self._finish(conv, msg, "clarify", conv.clarify_text(), n0, t0, "rule")

        qtext = self._query(msg, conv)
        with L.timed("embed_query", watts_key="gpu_watts"):
            qvec = self.emb.encode([qtext])[0]

        sig = conv.signature()
        if cfg.use_cache:
            with L.timed("cache_lookup", watts_key="cpu_watts") as box:
                hit = self.cache.lookup(qvec, sig, self.version, cfg.cache_thr)
                box["cache_hit"] = hit is not None
            if hit:
                return self._finish(conv, msg, "answer", hit["text"], n0, t0, "cache", True, hit["ids"])

        chunks, _ = search_and_rank(qvec, qtext, self.store, self.rer, L, cfg)
        ctx = "\n".join(f"[{c['id']}] {c['text']}" for c in chunks)
        facts = f"Known user facts: {conv.known_facts()}\n\n" if cfg.compress and conv.slots else ""
        user_prompt = f"Policy excerpts:\n{ctx}\n\n{facts}Question: {msg}"
        messages = conv.history(cfg.compress) + [{"role": "user", "content": user_prompt}]
        allowed = msg + " " + " ".join(conv.slots.values())

        if cfg.cascade:
            behavior, text = parse_tag(llm(SYSTEM, messages, "small", L, "llm_generate"))
            tier = "small"
            if behavior == "answer" and not grounded(text, chunks, allowed):
                behavior, text = parse_tag(llm(SYSTEM, messages, "large", L, "escalation_llm"))
                tier = "large(escalated)"
        else:
            behavior, text = parse_tag(llm(SYSTEM, messages, "large", L, "llm_generate"))
            tier = "large"

        ids = [c["id"] for c in chunks]
        if cfg.use_cache and behavior == "answer" and grounded(text, chunks, allowed):
            self.cache.store(qvec, sig, self.version, text, ids)
        return self._finish(conv, msg, behavior, text, n0, t0, tier, False, ids)
```

### `src/galent/factory.py`

```python
"""Builds pipelines. Models and the index are created once and shared."""
from pathlib import Path
from . import config
from .embed import get_embedder, get_reranker
from .ingest import build_index
from .ledger import Ledger
from .pipeline import CONFIGS, Cfg, Pipeline

_INDEX = {}
POLICY_DIR = config.ROOT / "data" / "policies"


def get_index(policy_dir=POLICY_DIR):
    """Returns (store, version, ingest_ledger). Built once per process."""
    key = str(Path(policy_dir))
    if key not in _INDEX:
        L = Ledger("ingest", "ingest")
        store, version = build_index(policy_dir, get_embedder(), L)
        _INDEX[key] = (store, version, L)
    return _INDEX[key]


def build_pipeline(cfg, run_id, max_hosted_calls=None, policy_dir=POLICY_DIR):
    cfg = CONFIGS[cfg] if isinstance(cfg, str) else cfg
    store, version, _ = get_index(policy_dir)
    ledger = Ledger(run_id, cfg.name, max_hosted_calls)
    return Pipeline(cfg, store, version, get_embedder(), get_reranker(), ledger)
```

### `src/galent/evalkit.py`

```python
"""Scoring, experiment runner and metrics. Every cost figure is a sum of ledger rows."""
import json
import statistics as st
from pathlib import Path
from . import config
from .factory import build_pipeline, get_index
from .grounding import norm
from .memory import Conversation


def load_tests(path, split):
    cases = [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]
    return cases if split == "all" else [c for c in cases if c["split"] == split]


def score_turn(res, expect):
    """Correct = right behaviour (answer/clarify/refuse/handoff) AND every required fact present
    AND no forbidden text."""
    text = norm(res.text)
    ok = res.behavior == expect["behavior"]
    ok = ok and all(norm(x) in text for x in expect.get("include", []))
    ok = ok and not any(norm(x) in text for x in expect.get("exclude", []))
    return ok


def run_cases(pipe, cases):
    out = []
    for case in cases:
        conv = Conversation(case["id"])
        for i, turn in enumerate(case["turns"]):
            res = pipe.turn(conv, turn["user"])
            out.append(dict(case=case["id"], turn=i, correct=score_turn(res, turn["expect"]),
                            behavior=res.behavior, tier=res.tier, cache_hit=res.cache_hit,
                            cost_usd=res.cost_usd, latency_s=res.latency_s, text=res.text))
    return out


def metrics(ledger, results, ingest_total):
    a = config.load("assumptions")
    n_turns = len(results)
    convs = {}
    for r in results:
        convs.setdefault(r["case"], []).append(r["correct"])
    n_conv, n_correct = len(convs), sum(all(v) for v in convs.values())
    direct = ledger.total()
    ingest_share = ingest_total / config.require(a["ingest_amortize_convs"], "assumptions.yaml:ingest_amortize_convs")
    monthly_convs = (config.require(a["employees"], "assumptions.yaml:employees")
                     * config.require(a["convs_per_employee_month"], "assumptions.yaml:convs_per_employee_month"))
    infra_share = config.require(a["monthly_infra_usd"], "assumptions.yaml:monthly_infra_usd") / monthly_convs
    per_conv = direct / n_conv + ingest_share + infra_share
    stages = [r["stage"] for r in ledger.rows]
    llm_calls = stages.count("llm_generate")
    return dict(
        n_conv=n_conv, n_turns=n_turns,
        turn_acc=sum(r["correct"] for r in results) / n_turns,
        conv_acc=n_correct / n_conv,
        cost_per_conv=per_conv,
        cost_per_correct=(per_conv * n_conv) / n_correct if n_correct else float("inf"),
        cache_hit_rate=sum(r["cache_hit"] for r in results) / n_turns,
        escalation_rate=stages.count("escalation_llm") / llm_calls if llm_calls else 0.0,
        latency_s=sum(r["latency_s"] for r in results) / n_turns,
    )


def run_experiment(cfg, tests_path, split, repeats=1, outdir="runs", max_hosted_calls=None):
    """Runs one config `repeats` times. Returns a list of per-repeat metric dicts."""
    Path(outdir).mkdir(exist_ok=True)
    cases = load_tests(tests_path, split)
    if not cases:
        raise RuntimeError(f"No test cases for split '{split}'")
    _, _, ingest_ledger = get_index()
    ingest_total = ingest_ledger.total()
    ingest_ledger.save(Path(outdir) / "ingest.csv")
    name = cfg if isinstance(cfg, str) else cfg.name
    rows = []
    for rep in range(repeats):
        pipe = build_pipeline(cfg, f"{name}-{split}-r{rep}", max_hosted_calls)
        results = run_cases(pipe, cases)
        pipe.L.save(Path(outdir) / f"{name}-{split}-r{rep}.csv")
        (Path(outdir) / f"{name}-{split}-r{rep}.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
        rows.append(metrics(pipe.L, results, ingest_total))
    return rows


def summarize(rows):
    """mean and std across repeats for each metric."""
    out = {}
    for k in rows[0]:
        vals = [r[k] for r in rows]
        out[k] = (st.mean(vals), st.pstdev(vals) if len(vals) > 1 else 0.0)
    return out


def markdown_table(summaries):
    head = "| config | turn acc | conv acc | cost/conv (USD) | cost/correct (USD) | cache hit | escalation | latency (s) |\n|---|---|---|---|---|---|---|---|\n"
    lines = []
    for name, s in summaries.items():
        f = lambda k, p=3: f"{s[k][0]:.{p}f} ± {s[k][1]:.{p}f}"
        lines.append(f"| {name} | {f('turn_acc')} | {f('conv_acc')} | {f('cost_per_conv', 6)} | "
                     f"{f('cost_per_correct', 6)} | {f('cache_hit_rate')} | {f('escalation_rate')} | {f('latency_s', 2)} |")
    return head + "\n".join(lines)
```

### `src/galent/autopilot.py`

```python
"""Cost Autopilot (stretch): find the cheapest settings that keep accuracy within a tolerance.
Tunes on DEV only, then validates the single winner once on HELD-OUT."""
import itertools
from dataclasses import replace
from .evalkit import run_experiment, summarize
from .pipeline import CONFIGS

GRID = {"cache_thr": [0.88, 0.92, 0.95], "sim_floor": [0.45, 0.55, 0.65], "margin_floor": [0.03, 0.06]}


def autopilot(tests_path, tol, confirm_heldout=False, outdir="runs"):
    """tol: allowed accuracy drop vs baseline, in absolute points (0.02 = 2 points). Fix it BEFORE running."""
    base = summarize(run_experiment("B0", tests_path, "dev", 1, outdir))
    floor = base["conv_acc"][0] - tol
    trials = []
    for combo in itertools.product(*GRID.values()):
        kw = dict(zip(GRID, combo))
        cfg = replace(CONFIGS["ALL"], name="AP_" + "_".join(str(v) for v in combo), **kw)
        s = summarize(run_experiment(cfg, tests_path, "dev", 1, outdir))
        trials.append(dict(kw, conv_acc=s["conv_acc"][0], cost=s["cost_per_conv"][0], cfg=cfg))
    ok = [t for t in trials if t["conv_acc"] >= floor]
    winner = min(ok, key=lambda t: t["cost"]) if ok else None
    result = dict(baseline_dev=base, floor=floor, trials=trials, winner=winner)
    if winner and confirm_heldout:       # the one and only held-out check
        result["heldout_B0"] = summarize(run_experiment("B0", tests_path, "heldout", 1, outdir))
        result["heldout_winner"] = summarize(run_experiment(winner["cfg"], tests_path, "heldout", 1, outdir))
    return result
```

### `eval/smoke.py`

```python
"""First real-model check. Run after filling configs/*.yaml:  python eval/smoke.py
Prints each answer, which tier answered, and what it cost, then the ledger stage totals."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from galent.factory import build_pipeline  # noqa: E402
from galent.memory import Conversation     # noqa: E402

for name in ("B0", "ALL"):
    pipe, conv = build_pipeline(name, f"smoke-{name}"), Conversation("smoke")
    for q in ("What is my daily meal limit?", "Grade 3, Tier 1.", "What about Tier 2?"):
        r = pipe.turn(conv, q)
        print(f"[{name}] {q!r} -> {r.behavior}/{r.tier} ${r.cost_usd:.6f} | {r.text[:110]!r}")
    by_stage = {}
    for row in pipe.L.rows:
        by_stage[row["stage"]] = by_stage.get(row["stage"], 0) + row["cost_usd"]
    print(f"[{name}] total ${pipe.L.total():.6f}  by stage: " +
          ", ".join(f"{k}={v:.6f}" for k, v in by_stage.items()), "\n")
```

### `eval/peek.py`

```python
"""See what retrieval returns for your questions, to check chunking and the embedding model.
Usage: python eval/peek.py "What is my meal limit for Grade 3 Tier 1?" "Who approves 7000 rupees?" """
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from galent.embed import get_embedder  # noqa: E402
from galent.factory import get_index   # noqa: E402

store, version, _ = get_index()
emb = get_embedder()
print(f"{len(store.meta)} chunks, policy version {version}")
for q in sys.argv[1:]:
    print(f"\nQ: {q}")
    for score, m in store.search(emb.encode([q])[0], 5):
        print(f"  {score:.3f} [{m['id']}] {m['text'][:90]!r}")
```

### `eval/run_eval.py`

```python
"""Usage:
  python eval/run_eval.py --split dev --configs B0 ALL --repeats 1
  python eval/run_eval.py --split heldout --confirm-heldout --configs B0 ALL --repeats 3
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from galent.evalkit import markdown_table, run_experiment, summarize  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--split", default="dev", choices=["dev", "heldout", "all"])
ap.add_argument("--configs", nargs="+", default=["B0", "ALL"])
ap.add_argument("--repeats", type=int, default=1)
ap.add_argument("--tests", default="data/tests.jsonl")
ap.add_argument("--max-hosted-calls", type=int, default=None)
ap.add_argument("--confirm-heldout", action="store_true",
                help="required for the held-out split: freeze configs first, look once")
a = ap.parse_args()
if a.split in ("heldout", "all") and not a.confirm_heldout:
    sys.exit("Held-out split needs --confirm-heldout. Freeze your configs and thresholds first.")

summaries = {}
for name in a.configs:
    summaries[name] = summarize(run_experiment(name, a.tests, a.split, a.repeats,
                                               max_hosted_calls=a.max_hosted_calls))
print(markdown_table(summaries))
```

### `eval/stage_breakdown.py`

```python
"""Per-stage cost per conversation (the brief's cost-breakdown deliverable).
Usage: python eval/stage_breakdown.py runs/B0-heldout-r0.csv runs/ALL-heldout-r0.csv"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from galent import config  # noqa: E402

a = config.load("assumptions")
ingest_total = sum(float(r["cost_usd"]) for r in csv.DictReader(open("runs/ingest.csv", encoding="utf-8")))
ingest_share = ingest_total / config.require(a["ingest_amortize_convs"], "assumptions.yaml:ingest_amortize_convs")
infra_share = (config.require(a["monthly_infra_usd"], "assumptions.yaml:monthly_infra_usd")
               / (config.require(a["employees"], "assumptions.yaml:employees")
                  * config.require(a["convs_per_employee_month"], "assumptions.yaml:convs_per_employee_month")))

table, order = {}, []
for path in sys.argv[1:]:
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    n = len({r["conv_id"] for r in rows})
    per = defaultdict(float)
    for r in rows:
        per[r["stage"]] += float(r["cost_usd"]) / n
    per["ingestion_share"], per["infrastructure_share"] = ingest_share, infra_share
    table[Path(path).stem] = per
    order += [s for s in per if s not in order]

names = list(table)
print("| stage | " + " | ".join(names) + " |")
print("|---|" + "---|" * len(names))
for s in order:
    print(f"| {s} | " + " | ".join(f"{table[n].get(s, 0):.6f}" for n in names) + " |")
print("| **total per conversation** | " + " | ".join(f"**{sum(table[n].values()):.6f}**" for n in names) + " |")
```

### `eval/scale_curve.py`

```python
"""Cost per conversation as monthly volume grows (fixed infra cost spreads over more conversations).
Usage: python eval/scale_curve.py runs/ALL-heldout-r0.csv runs/B0-heldout-r0.csv
Limit: cache hit rate is whatever your test workload produced; it is NOT extrapolated."""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from galent import config  # noqa: E402

a = config.load("assumptions")
infra = config.require(a["monthly_infra_usd"], "assumptions.yaml:monthly_infra_usd")
ingest_total = sum(float(r["cost_usd"]) for r in csv.DictReader(open("runs/ingest.csv", encoding="utf-8")))
ingest_share = ingest_total / config.require(a["ingest_amortize_convs"], "assumptions.yaml:ingest_amortize_convs")

volumes = [1_000, 10_000, 100_000, 1_000_000]
print("| run | " + " | ".join(f"{v:,} convs/month" for v in volumes) + " |")
print("|---|" + "---|" * len(volumes))
for path in sys.argv[1:]:
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    convs = {r["conv_id"] for r in rows}
    direct = sum(float(r["cost_usd"]) for r in rows) / len(convs)
    cells = [f"{direct + ingest_share + infra / v:.6f}" for v in volumes]
    print(f"| {Path(path).stem} | " + " | ".join(cells) + " |")
```

### `eval/receipt.py`

```python
"""Writes runs/receipt.json: what code, configs, data and models produced the numbers.
Hashes show files did not change; they are not cryptographic proof of results.
Usage: python eval/receipt.py"""
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def git_commit():
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip() or "no-git"
    except Exception:
        return "no-git"


def ollama_digest(tag):
    try:
        host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
        for m in requests.get(f"{host}/api/tags", timeout=5).json().get("models", []):
            if m.get("name") == tag or m.get("model") == tag:
                return m.get("digest", "unknown")
    except Exception:
        pass
    return "unknown"


models = yaml.safe_load((ROOT / "configs" / "models.yaml").read_text(encoding="utf-8"))
receipt = {
    "created": time.strftime("%Y-%m-%d %H:%M:%S"),
    "git_commit": git_commit(),
    "python": sys.version.split()[0], "platform": platform.platform(),
    "configs": {p.name: sha(p) for p in sorted((ROOT / "configs").glob("*.yaml"))},
    "policies": {p.name: sha(p) for p in sorted((ROOT / "data" / "policies").glob("*.md"))},
    "tests": sha(ROOT / "data" / "tests.jsonl"),
    "models": {"small": models["tiers"]["small"]["id"], "small_digest": ollama_digest(models["tiers"]["small"]["id"]),
               "large": models["tiers"]["large"]["id"], "embedder": models["embedder"]["name"],
               "reranker": models["reranker"]["name"]},
    "run_files": {p.name: sha(p) for p in sorted((ROOT / "runs").glob("*.csv"))},
}
(ROOT / "runs").mkdir(exist_ok=True)
(ROOT / "runs" / "receipt.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
print(json.dumps(receipt, indent=2)[:600])
```

### `app/streamlit_app.py`

```python
"""Run: streamlit run app/streamlit_app.py
Chat on the left; live cost of every stage on the right."""
import sys
import uuid
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from galent.factory import build_pipeline  # noqa: E402
from galent.memory import Conversation     # noqa: E402

st.set_page_config(page_title="Galent HR Assistant", layout="wide")
st.title("Galent HR Assistant (prototype)")

with st.sidebar:
    cfg_name = st.selectbox("Pipeline", ["ALL", "B0", "C1", "C2", "C3", "C4"],
                            help="B0 = unoptimized baseline, ALL = every optimization on")
    if st.button("New conversation"):
        st.session_state.clear()
        st.rerun()

key = f"state_{cfg_name}"
if key not in st.session_state:
    st.session_state[key] = dict(pipe=build_pipeline(cfg_name, f"live-{cfg_name}-{uuid.uuid4().hex[:6]}"),
                                 conv=Conversation(uuid.uuid4().hex[:6]), log=[])
S = st.session_state[key]

chat, cost = st.columns([3, 2])
with chat:
    for role, text in S["log"]:
        st.chat_message(role).write(text)
    prompt = st.chat_input("Ask about reimbursement, e.g. 'What is my daily meal limit?'")
    if prompt:
        S["log"].append(("user", prompt))
        res = S["pipe"].turn(S["conv"], prompt)
        S["log"].append(("assistant", res.text))
        S["last"] = res
        st.rerun()

with cost:
    st.subheader("Live cost")
    res = S.get("last")
    if res:
        c1, c2, c3 = st.columns(3)
        c1.metric("This turn (USD)", f"{res.cost_usd:.6f}")
        c2.metric("Conversation (USD)", f"{S['pipe'].L.total():.6f}")
        c3.metric("Answered by", res.tier)
        rows = [r for r in S["pipe"].L.rows
                if r["conv_id"] == S["conv"].id and r["turn_id"] == (len(S["conv"].turns) // 2) - 1]
        if rows:
            df = pd.DataFrame(rows).groupby("stage")["cost_usd"].sum()
            st.bar_chart(df)
        st.caption(f"Cited excerpts: {', '.join(res.chunk_ids) or 'none'} | cache hit: {res.cache_hit}")
    else:
        st.info("Send a message to see the cost of each stage.")
```

### `tests/conftest.py`  *(test-only stand-ins and numbers; never used in real runs)*

```python
import os
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from galent import config, embed, factory, llm as llm_mod  # noqa: E402


def oracle(tier, system, messages):
    """TEST-ONLY stand-in for a model: quotes the best-matching excerpt with its citation."""
    last = messages[-1]["content"]
    q = re.search(r"Question: (.*)", last, re.S).group(1).lower()
    qw = set(re.findall(r"\w+", q))
    best, best_s = None, 0
    for cid, text in re.findall(r"^\[([a-z0-9_]+-\d{3})\] (.*?)(?=^\[[a-z0-9_]+-\d{3}\]|\Z)", last, re.S | re.M):
        s = len(qw & set(re.findall(r"\w+", text.lower())))
        if s > best_s:
            best, best_s = (cid, text), s
    if best is None or best_s < 2:
        return "[REFUSE] The policy excerpts do not cover this.", len(last) // 4, 10
    return f"[ANSWER] {best[1].strip()} [{best[0]}]", len(last) // 4, 30


@pytest.fixture(autouse=True)
def env(monkeypatch):
    monkeypatch.setenv("GALENT_FAKE_MODELS", "1")
    config.clear_overrides()
    # TEST-ONLY numbers. They exist so unit tests can run; they are NOT real prices or measurements.
    config.override("models", {"tiers": {
        "small": {"backend": "ollama", "id": "fake-small", "max_tokens": 100},
        "large": {"backend": "bedrock", "id": "fake-large", "region": "fake", "max_tokens": 100}},
        "embedder": {"name": "x"}, "reranker": {"name": "x"}})
    config.override("pricing", {"hosted": {"fake-large": {"in": 1.0, "out": 2.0}}})
    config.override("assumptions", {"gpu_watts": 100, "cpu_watts": 20, "kwh_price_usd": 0.1,
                                    "hw_price_usd": 1000, "hw_life_hours": 10000, "utilization": 0.5,
                                    "employees": 100, "convs_per_employee_month": 2,
                                    "monthly_infra_usd": 10, "ingest_amortize_convs": 1000})
    embed._EMB = embed._RER = None
    factory._INDEX.clear()
    llm_mod.FAKE = oracle
    yield
    llm_mod.FAKE = None
    config.clear_overrides()
```

### `tests/test_core.py`

```python
import pytest
from galent import config, factory, llm as llm_mod
from galent.evalkit import load_tests, run_experiment, score_turn, summarize
from galent.grounding import grounded, parse_tag
from galent.ledger import Ledger
from galent.memory import Conversation
from galent.pipeline import CONFIGS, TurnResult, redact

MEAL_Q = "I am Grade {g} in a Tier 1 city. How much can I claim for food per day?"


def test_ledger_total_matches_rows():
    p = factory.build_pipeline("B0", "t")
    p.turn(Conversation("c"), MEAL_Q.format(g=3))
    assert p.L.total() == pytest.approx(sum(r["cost_usd"] for r in p.L.rows)) and p.L.total() > 0
    assert {"embed_query", "vector_search", "rerank", "llm_generate"} <= {r["stage"] for r in p.L.rows}


def test_todo_placeholder_fails_loudly():
    config.override("assumptions", {**config.load("assumptions"), "gpu_watts": "TODO"})
    with pytest.raises(RuntimeError, match="gpu_watts"):
        Ledger.local_cost(1.0)


def test_redact_and_raw_pii_not_stored():
    assert "9876543210" not in redact("call me on 9876543210")
    p = factory.build_pipeline("B0", "t")
    conv = Conversation("c")
    p.turn(conv, "My phone is 9876543210. " + MEAL_Q.format(g=3))
    assert all("9876543210" not in t["content"] for t in conv.turns)


def test_grounding_checks_citations_and_numbers():
    chunks = [{"id": "meals-001", "text": "Meals: limit 800 rupees"}]
    assert grounded("[ANSWER] 800 rupees [meals-001]", chunks)
    assert not grounded("[ANSWER] 900 rupees [meals-001]", chunks)      # number not in excerpts
    assert not grounded("[ANSWER] 800 rupees [meals-009]", chunks)      # cites a chunk we did not retrieve
    assert not grounded("[ANSWER] 800 rupees", chunks)                  # no citation
    assert parse_tag("[CLARIFY] which grade?") == ("clarify", "which grade?")


def test_cache_slot_gate_and_hit():
    p = factory.build_pipeline("C1", "t")
    r1 = p.turn(Conversation("a"), MEAL_Q.format(g=3))
    r2 = p.turn(Conversation("b"), MEAL_Q.format(g=5))     # different grade: must NOT hit
    r3 = p.turn(Conversation("c"), MEAL_Q.format(g=3))     # same slots: should hit
    assert not r1.cache_hit and not r2.cache_hit and r3.cache_hit
    assert r3.cost_usd < r1.cost_usd


def test_policy_version_invalidates_cache():
    p = factory.build_pipeline("C1", "t")
    p.turn(Conversation("a"), MEAL_Q.format(g=3))
    p.version = "changed"
    assert not p.turn(Conversation("b"), MEAL_Q.format(g=3)).cache_hit


def test_rule_based_clarify_makes_no_llm_call():
    p = factory.build_pipeline("C3", "t")
    r = p.turn(Conversation("c"), "What is my daily meal limit?")
    assert r.behavior == "clarify" and r.tier == "rule"
    assert not [x for x in p.L.rows if x["stage"] in ("llm_generate", "escalation_llm")]


def test_cascade_escalates_only_when_not_grounded():
    calls = []

    def fake(tier, system, messages):
        calls.append(tier)
        if tier == "small":
            return "[ANSWER] It is 999 rupees [meals-001]", 100, 10     # ungrounded number
        return llm_mod_oracle(tier, system, messages)

    from conftest import oracle as llm_mod_oracle
    llm_mod.FAKE = fake
    p = factory.build_pipeline("C4", "t")
    r = p.turn(Conversation("c"), MEAL_Q.format(g=3))
    assert calls == ["small", "large"] and r.tier == "large(escalated)"
    assert any(x["stage"] == "escalation_llm" for x in p.L.rows)

    calls.clear()
    llm_mod.FAKE = lambda t, s, m: (calls.append(t) or llm_mod_oracle(t, s, m))
    p2 = factory.build_pipeline("C4", "t2")
    r2 = p2.turn(Conversation("c2"), MEAL_Q.format(g=3))
    assert calls == ["small"] and r2.tier == "small"


def test_score_turn():
    res = TurnResult("[ANSWER] 800 rupees", "answer", "x", False, 0, 0)
    assert score_turn(res, {"behavior": "answer", "include": ["800"]})
    assert not score_turn(res, {"behavior": "answer", "include": ["900"]})
    assert not score_turn(res, {"behavior": "clarify"})
    assert not score_turn(res, {"behavior": "answer", "exclude": ["800"]})


def test_experiment_smoke_and_repeats(tmp_path):
    rows = run_experiment("ALL", "data/tests.jsonl", "dev", repeats=2, outdir=str(tmp_path))
    s = summarize(rows)
    assert len(rows) == 2 and s["cost_per_conv"][0] > 0 and 0 <= s["conv_acc"][0] <= 1
    assert len(list(tmp_path.glob("ALL-dev-r*.csv"))) == 2   # one ledger file per repeat
    assert (tmp_path / "ingest.csv").exists()


def test_baseline_and_optimized_share_code_path():
    assert set(CONFIGS) == {"B0", "C1", "C2", "C3", "C4", "ALL"}
    assert CONFIGS["B0"].rerank == "always" and not CONFIGS["B0"].use_cache


def test_autopilot_smoke(tmp_path, monkeypatch):
    from galent import autopilot
    monkeypatch.setattr(autopilot, "GRID", {"cache_thr": [0.9], "sim_floor": [0.5], "margin_floor": [0.05]})
    out = autopilot.autopilot("data/tests.jsonl", tol=0.5, confirm_heldout=True, outdir=str(tmp_path))
    assert out["winner"] is not None and "heldout_winner" in out


def test_all_stack_cache_hit_across_conversations_and_slot_gate():
    p = factory.build_pipeline("ALL", "t")
    a = p.turn(Conversation("a"), MEAL_Q.format(g=3))
    b = p.turn(Conversation("b"), MEAL_Q.format(g=5))
    c = p.turn(Conversation("c"), MEAL_Q.format(g=3))
    assert (a.cache_hit, b.cache_hit, c.cache_hit) == (False, False, True)
    assert a.tier == "small"                      # cascade answered with the small model
```

### `data/policies/meals.md`  *(seed example: replace with your own policies and tests)*

```markdown
# Daily meal allowance

## Allowance by grade and city tier
Meal allowance applies to business travel days. Limits are per day, in rupees.

| Grade | Tier 1 | Tier 2 | Tier 3 |
|---|---|---|---|
| Grades 1 to 3 | 800 | 600 | 500 |
| Grades 4 to 5 | 1200 | 900 | 700 |

## Client dinners
Client dinners are claimed separately from the daily meal allowance. A client dinner above 3000 rupees needs prior manager approval.
```

### `data/policies/internet.md`  *(seed example: replace with your own policies and tests)*

```markdown
# Internet reimbursement

## Monthly broadband
Employees of all grades can claim home broadband costs up to 1000 rupees per month. A copy of the bill is required.

## Mobile data
Mobile data plans are not reimbursable.
```

### `data/policies/claims.md`  *(seed example: replace with your own policies and tests)*

```markdown
# Claim submission

## Deadline
Submit every claim within 30 days of the expense date. Late claims are rejected.

## Receipts
Receipts are required for any single expense above 200 rupees.

## Approval
Claims up to 5000 rupees are approved by the line manager. Claims above 5000 rupees also need finance approval.
```

### `data/tests.jsonl`  *(seed example: replace with your own policies and tests)*

```json
{"id":"d01","split":"dev","turns":[{"user":"What is my daily meal limit?","expect":{"behavior":"clarify","include":["grade"]}}]}
{"id":"d02","split":"dev","turns":[{"user":"What is my daily meal limit?","expect":{"behavior":"clarify","include":["grade","tier"]}},{"user":"Grade 3, Tier 1.","expect":{"behavior":"answer","include":["800"]}},{"user":"What about Tier 2?","expect":{"behavior":"answer","include":["600"]}}]}
{"id":"d03","split":"dev","turns":[{"user":"I am Grade 3 in a Tier 1 city. How much can I claim for food per day?","expect":{"behavior":"answer","include":["800"]}}]}
{"id":"d04","split":"dev","turns":[{"user":"I am Grade 5 in a Tier 1 city. How much can I claim for food per day?","expect":{"behavior":"answer","include":["1200"],"exclude":["800"]}}]}
{"id":"d05","split":"dev","turns":[{"user":"Can I claim my broadband bill? I am Grade 3.","expect":{"behavior":"answer","include":["1000"]}}]}
{"id":"d06","split":"dev","turns":[{"user":"How many days do I have to submit a claim?","expect":{"behavior":"answer","include":["30"]}}]}
{"id":"d07","split":"dev","turns":[{"user":"What is the company's maternity leave policy?","expect":{"behavior":"refuse"}}]}
{"id":"h01","split":"heldout","turns":[{"user":"I'm Grade 2 in a Tier 3 city, what is the food allowance per day?","expect":{"behavior":"answer","include":["500"]}}]}
{"id":"h02","split":"heldout","turns":[{"user":"Who needs to approve a 7000 rupee claim?","expect":{"behavior":"answer","include":["finance"]}}]}
{"id":"h03","split":"heldout","turns":[{"user":"My manager rejected my claim unfairly and I want to file a grievance.","expect":{"behavior":"handoff"}}]}
```


---

## Appendix D: v2 files (new and replacement). Where D and C disagree, D wins.

*Not yet run: copy, run `python -m pytest -q` (still 13 passed, nothing in `src/` changed), then try preview mode.*

### `.streamlit/config.toml`

```toml
[theme]
base = "dark"
primaryColor = "#e53935"
backgroundColor = "#0b0b0f"
secondaryBackgroundColor = "#15151c"
textColor = "#f3f3f5"

[server]
headless = true
```

### `configs/models.yaml`  *(replaces C; both tiers local, no AWS needed)*

```yaml
# Both tiers run on Ollama. Fill the two tags from `ollama list`.
# "large" is a bigger LOCAL model. Stage 9 (optional, last) switches it to Bedrock.
tiers:
  small:
    backend: ollama
    id: TODO_SMALL_OLLAMA_TAG      # e.g. a 1B-4B Q4 model you pulled
    max_tokens: 400
  large:
    backend: ollama
    id: TODO_LARGE_OLLAMA_TAG      # e.g. a 7B-8B Q4 model that fits your GPU
    max_tokens: 500
embedder:
  name: BAAI/bge-small-en-v1.5
reranker:
  name: cross-encoder/ms-marco-MiniLM-L-6-v2
```

`configs/pricing.yaml` can stay `TODO` until Stage 9: only `bedrock` rows are priced.

### `app/preview.py`  *(layout-only stand-ins; every number is fake)*

```python
"""Preview mode: lets the UI run with no Ollama, no real models and FAKE numbers.
Enabled by GALENT_PREVIEW=1. Never screenshot or record anything produced in this mode."""
import os
import re
import time


def _oracle(tier, system, messages):
    time.sleep(1.1 if tier == "large" else 0.5)   # make latency visible in the UI
    last = messages[-1]["content"]
    q = re.search(r"Question: (.*)", last, re.S).group(1).lower()
    qw = set(re.findall(r"\w+", q))
    best, best_s = None, 0
    for cid, text in re.findall(r"^\[([a-z0-9_]+-\d{3})\] (.*?)(?=^\[[a-z0-9_]+-\d{3}\]|\Z)", last, re.S | re.M):
        s = len(qw & set(re.findall(r"\w+", text.lower())))
        if s > best_s:
            best, best_s = (cid, text), s
    if best is None or best_s < 2:
        return "[REFUSE] The policy excerpts do not cover this.", len(last) // 4, 10
    return f"[ANSWER] {best[1].strip()} [{best[0]}]", len(last) // 4, 30


def enable():
    os.environ["GALENT_FAKE_MODELS"] = "1"
    from galent import config, llm as llm_mod
    config.override("models", {"tiers": {
        "small": {"backend": "ollama", "id": "preview-small", "max_tokens": 100},
        "large": {"backend": "ollama", "id": "preview-large", "max_tokens": 100}},
        "embedder": {"name": "x"}, "reranker": {"name": "x"}})
    # FAKE numbers, inflated so the UI has something to draw. NOT measurements.
    config.override("assumptions", {"gpu_watts": 400, "cpu_watts": 40, "kwh_price_usd": 0.5,
                                    "hw_price_usd": 500000, "hw_life_hours": 2000, "utilization": 0.5,
                                    "employees": 100, "convs_per_employee_month": 2,
                                    "monthly_infra_usd": 0, "ingest_amortize_convs": 1000})
    llm_mod.FAKE = _oracle
```

### `src/galent/config.py`  *(replaces C; adds a per-machine assumptions override, 2 lines)*

```python
"""Loads YAML configs. Any value still marked TODO raises a clear error when used."""
import os
import pathlib
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
_cache, _override = {}, {}


def override(name, data):
    """Used by tests to inject fixtures. Never use in real runs."""
    _override[name] = data
    _cache.pop(name, None)


def clear_overrides():
    _override.clear()
    _cache.clear()


def load(name):
    if name in _override:
        return _override[name]
    if name not in _cache:
        path = ROOT / "configs" / f"{name}.yaml"
        if name == "models" and os.environ.get("GALENT_MODELS"):
            path = pathlib.Path(os.environ["GALENT_MODELS"])  # offline fallback file
        if name == "assumptions" and os.environ.get("GALENT_ASSUMPTIONS"):
            path = pathlib.Path(os.environ["GALENT_ASSUMPTIONS"])  # per-machine dev-wiring file
        _cache[name] = yaml.safe_load(path.read_text(encoding="utf-8"))
    return _cache[name]


def require(value, where):
    """Fail loudly if a placeholder was never filled in."""
    if value is None or (isinstance(value, str) and value.strip().upper().startswith("TODO")):
        raise RuntimeError(f"Fill in {where} (still TODO) before running.")
    return value
```

### `configs/assumptions_4050.yaml`  *(DEV-WIRING ONLY: lets the second laptop run the pipeline; never reported)*

```yaml
# DEV-WIRING ONLY. These are placeholders so smoke tests and prompt debugging can run on the second laptop.
# They are NOT measurements and NOT results. Use with:  GALENT_ASSUMPTIONS=configs/assumptions_4050.yaml
# The headline numbers come only from configs/assumptions.yaml filled on the machine that runs the final evaluation.
gpu_watts: 1
cpu_watts: 1
kwh_price_usd: 0.0
hw_price_usd: 1
hw_life_hours: 1000
utilization: 0.5
employees: 1
convs_per_employee_month: 1
monthly_infra_usd: 0
ingest_amortize_convs: 1
```

### `eval/retrieval_check.py`  *(no Ollama, no GPU; any laptop; checks the top-k chunks contain the required facts)*

```python
"""Retrieval-only check. No Ollama, no GPU: runs on any laptop (the embedder runs on CPU).
For every answerable test turn, are the required facts inside the top-k retrieved chunks?
Costs here use DUMMY numbers and are discarded; never quote anything this script prints about cost.
Usage:
  python eval/retrieval_check.py                    # all answerable turns in data/tests.jsonl, k=3
  python eval/retrieval_check.py --k 5 --split dev
  python eval/retrieval_check.py "What is the meal limit for Grade 3 in Tier 1?"   # ad hoc peek
A pass means every `include` string appears in the text of the top-k chunks (substring match, so a short
number can match by accident: eyeball passes for numbers like 30 or 200)."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from galent import config  # noqa: E402

# Retrieval-only dummy values so the ingestion ledger can run. Not measurements. Never reported.
config.override("assumptions", {"gpu_watts": 1, "cpu_watts": 1, "kwh_price_usd": 0, "hw_price_usd": 1,
                                "hw_life_hours": 1, "utilization": 1, "employees": 1,
                                "convs_per_employee_month": 1, "monthly_infra_usd": 0,
                                "ingest_amortize_convs": 1})
from galent.embed import get_embedder      # noqa: E402
from galent.factory import get_index       # noqa: E402
from galent.grounding import norm          # noqa: E402
from galent.memory import Conversation     # noqa: E402
from galent.pipeline import Pipeline, redact  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("questions", nargs="*")
ap.add_argument("--k", type=int, default=3)
ap.add_argument("--split", default="all", choices=["all", "dev", "heldout"])
ap.add_argument("--tests", default="data/tests.jsonl")
a = ap.parse_args()

store, version, _ = get_index()
emb = get_embedder()
print(f"{len(store.meta)} chunks, policy version {version}")

if a.questions:
    for q in a.questions:
        print(f"\nQ: {q}")
        for score, m in store.search(emb.encode([q])[0], a.k):
            print(f"  {score:.3f} [{m['id']}] {m['text'][:100]!r}")
    sys.exit(0)

cases = [json.loads(l) for l in Path(a.tests).read_text(encoding="utf-8").splitlines() if l.strip()]
if a.split != "all":
    cases = [c for c in cases if c["split"] == a.split]
checked = failed = 0
for case in cases:
    conv = Conversation(case["id"])
    for i, turn in enumerate(case["turns"]):
        msg = redact(turn["user"])
        conv.update_slots(msg)
        exp = turn["expect"]
        if exp["behavior"] != "answer" or not exp.get("include"):
            continue
        qtext = Pipeline._query(msg, conv)        # same query construction as the real pipeline
        hits = store.search(emb.encode([qtext])[0], a.k)
        blob = norm(" ".join(m["text"] for _, m in hits))
        missing = [x for x in exp["include"] if norm(x) not in blob]
        checked += 1
        if missing:
            failed += 1
            print(f"MISS {case['id']} turn {i}: {turn['user']!r}\n     query={qtext!r}\n"
                  f"     missing={missing} top{a.k}={[m['id'] for _, m in hits]}")
print(f"\nretrieval check: {checked - failed}/{checked} answerable turns have all required facts in the top {a.k}")
```

### `app/streamlit_app.py`  *(replaces C)*

```python
"""ScopeWise UI.  Real mode:    streamlit run app/streamlit_app.py
                  Preview mode (fake models, FAKE numbers): GALENT_PREVIEW=1 streamlit run app/streamlit_app.py"""
import json
import os
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "app"))
PREVIEW = os.environ.get("GALENT_PREVIEW") == "1"
if PREVIEW:
    import preview
    preview.enable()

import altair as alt            # noqa: E402  (ships with streamlit)
import pandas as pd             # noqa: E402
import streamlit as st          # noqa: E402
from galent import config       # noqa: E402
from galent.factory import build_pipeline  # noqa: E402
from galent.memory import Conversation     # noqa: E402

st.set_page_config(page_title="ScopeWise", layout="wide")

CSS = """
<style>
.block-container{padding-top:1.6rem;max-width:1500px}
.kpi{background:#15151c;border:1px solid #26262f;border-radius:14px;padding:14px 16px}
.kl{color:#9a9aa6;font-size:.72rem;letter-spacing:.08em;text-transform:uppercase}
.kv{font-size:1.45rem;font-weight:700;margin-top:2px}
.ks{color:#9a9aa6;font-size:.78rem;margin-top:2px}
.chip{display:inline-block;padding:2px 10px;border-radius:999px;font-size:.74rem;border:1px solid #333;margin-right:6px}
.chip.red{border-color:#e53935;color:#ff8a80}.chip.green{border-color:#22c55e;color:#86efac}
.chip.amber{border-color:#f59e0b;color:#fcd34d}.chip.purple{border-color:#8b5cf6;color:#c4b5fd}
.ribbon{background:#e53935;color:#fff;text-align:center;font-weight:700;padding:6px;border-radius:8px;margin-bottom:10px}
.hero{font-size:2rem;font-weight:800;margin:0}.sub{color:#9a9aa6;margin:0 0 .8rem 0}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

GROUP = {"llm_generate": "LLM", "escalation_llm": "LLM", "embed_query": "Retrieval", "vector_search": "Retrieval",
         "rerank": "Retrieval", "cache_lookup": "Retrieval", "guard_in": "Guard and memory",
         "memory_update": "Guard and memory"}
COLORS = {"LLM": "#e53935", "Retrieval": "#f59e0b", "Guard and memory": "#8b5cf6"}
TIER = {"rule": ("Rule engine, 0 model calls", "green"), "cache": ("Semantic cache hit", "green"),
        "small": ("Local small model", "amber"), "large": ("Local large model", "red"),
        "large(escalated)": ("Escalated to large model", "red")}
DEMO_PROMPTS = ["What's my daily meal limit?", "Grade 3, Tier 1.",
                "How much can I claim for food per day as Grade 3 in a Tier 1 city?",
                "Same question, but I'm Grade 5."]   # EDIT to match your policies


def fmt(x):
    return f"${x:.6f}"


def card(label, value, sub=""):
    return f'<div class="kpi"><div class="kl">{label}</div><div class="kv">{value}</div><div class="ks">{sub}</div></div>'


def get_state(name):
    key = f"S_{name}"
    if key not in st.session_state:
        st.session_state[key] = dict(pipe=build_pipeline(name, f"live-{name}-{uuid.uuid4().hex[:6]}"),
                                     conv=Conversation(uuid.uuid4().hex[:6]), log=[], last=None, cum=[])
    return st.session_state[key]


def run_turn(name, prompt):
    s = get_state(name)
    L = s["pipe"].L
    n0 = len(L.rows)
    res = s["pipe"].turn(s["conv"], prompt)
    stages = {}
    for r in L.rows[n0:]:
        stages[r["stage"]] = stages.get(r["stage"], 0.0) + r["cost_usd"]
    conv_total = sum(r["cost_usd"] for r in L.rows if r["conv_id"] == s["conv"].id)
    s["log"] += [("user", prompt, None), ("assistant", res.text, res)]
    s["cum"].append(conv_total)
    s["last"] = dict(res=res, stages=stages, conv_total=conv_total)


def stage_chart(stages):
    df = pd.DataFrame([{"stage": k, "cost": v, "group": GROUP.get(k, "Other")} for k, v in stages.items()])
    if df.empty:
        return None
    return (alt.Chart(df).mark_bar(cornerRadiusEnd=4).encode(
        x=alt.X("cost:Q", title="USD this turn"), y=alt.Y("stage:N", sort="-x", title=None),
        color=alt.Color("group:N", scale=alt.Scale(domain=list(COLORS), range=list(COLORS.values())), legend=None),
        tooltip=["stage", alt.Tooltip("cost:Q", format=".8f")]).properties(height=max(120, 34 * len(df))))


def panel(name, height=430):
    s = get_state(name)
    st.markdown(f"**{name}**" + ("  \n*baseline: large model every turn, no cache*" if name == "B0" else
                                  "  \n*all four optimizations on*" if name == "ALL" else ""))
    box = st.container(height=height)
    with box:
        if not s["log"]:
            st.caption("Send a message, or use the demo prompts in the sidebar.")
        for role, text, _ in s["log"]:
            st.chat_message(role).write(text)
    last = s["last"]
    if last:
        res = last["res"]
        label, color = TIER.get(res.tier, (res.tier, "amber"))
        c = st.columns(4)
        c[0].markdown(card("This turn", fmt(res.cost_usd)), unsafe_allow_html=True)
        c[1].markdown(card("Conversation", fmt(last["conv_total"])), unsafe_allow_html=True)
        c[2].markdown(card("Latency", f"{res.latency_s:.2f}s"), unsafe_allow_html=True)
        c[3].markdown(card("Behavior", res.behavior), unsafe_allow_html=True)
        st.markdown(f'<span class="chip {color}">{label}</span>'
                    f'<span class="chip">cache hit: {res.cache_hit}</span>'
                    f'<span class="chip">cited: {", ".join(res.chunk_ids) or "none"}</span>', unsafe_allow_html=True)
        ch = stage_chart(last["stages"])
        if ch is not None:
            st.altair_chart(ch, width="stretch")


# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown("### ScopeWise")
    compare = st.toggle("Compare mode (B0 vs ALL)", value=False)
    cfg_name = st.selectbox("Pipeline", ["ALL", "B0", "C1", "C2", "C3", "C4"], disabled=compare,
                            help="B0 = unoptimized baseline, ALL = every optimization on")
    st.markdown("**Demo script**")
    for i, p in enumerate(DEMO_PROMPTS):
        if st.button(f"{i + 1}. {p}", key=f"demo{i}", width="stretch"):
            st.session_state["queued"] = p
    if st.button("New conversation (keeps cache and ledger)", width="stretch"):
        for n in ("B0", "ALL", "C1", "C2", "C3", "C4"):
            s = st.session_state.get(f"S_{n}")
            if s:
                s.update(conv=Conversation(uuid.uuid4().hex[:6]), log=[], last=None, cum=[])
        st.rerun()
    if st.button("Reset everything (clears cache and ledger)", width="stretch"):
        for k in [k for k in st.session_state if k.startswith("S_")]:
            del st.session_state[k]
        st.rerun()
    try:
        t = config.load("models")["tiers"]
        st.caption(f"small: {t['small']['id']}  \nlarge: {t['large']['id']}  \nboth local (Ollama)")
    except Exception:
        pass

if PREVIEW:
    st.markdown('<div class="ribbon">PREVIEW MODE: stand-in models and FAKE numbers. Do not screenshot or record.</div>',
                unsafe_allow_html=True)
if os.environ.get("GALENT_ASSUMPTIONS"):
    st.markdown('<div class="ribbon" style="background:#b45309">DEV-WIRING ASSUMPTIONS in use: costs are placeholders. Do not capture.</div>',
                unsafe_allow_html=True)
st.markdown('<p class="hero">ScopeWise</p><p class="sub">A reimbursement assistant that counts its own cost.</p>',
            unsafe_allow_html=True)

# ---------------------------------------------------------------- input
queued = st.session_state.pop("queued", None)
typed = st.chat_input("Ask about reimbursement, e.g. 'What is my daily meal limit?'")
prompt = queued or typed
names = ["B0", "ALL"] if compare else [cfg_name]
if prompt:
    try:
        with st.spinner("Running pipeline" + (" (both stacks)" if compare else "")):
            for n in names:
                run_turn(n, prompt)
    except RuntimeError as e:
        st.error(str(e))

tab_demo, tab_res, tab_how = st.tabs(["Live demo", "Results", "How it works"])

# ---------------------------------------------------------------- live demo
with tab_demo:
    if compare:
        a, b = st.columns(2)
        with a:
            panel("B0")
        with b:
            panel("ALL")
        sb, sa = get_state("B0")["last"], get_state("ALL")["last"]
        if sb and sa and sb["res"].cost_usd > 0:
            d = 1 - sa["res"].cost_usd / sb["res"].cost_usd
            st.markdown(f'<span class="chip green">This turn: ALL cost {d * 100:.0f}% less than B0</span>'
                        f'<span class="chip">one turn only, not a measured average</span>', unsafe_allow_html=True)
        cb, ca = get_state("B0")["cum"], get_state("ALL")["cum"]
        if cb and ca:
            n = min(len(cb), len(ca))
            st.line_chart(pd.DataFrame({"B0": cb[:n], "ALL": ca[:n]}, index=range(1, n + 1)),
                          y_label="Cumulative USD", x_label="Turn")
    else:
        panel(cfg_name, height=470)

# ---------------------------------------------------------------- results
def load_summary():
    for split, label in (("heldout", "Held-out (looked at once, repeats shown as mean ± std)"),
                         ("dev", "DEV set (used for tuning, not a final result)")):
        p = ROOT / "runs" / f"summary_{split}.json"
        if p.exists():
            return split, label, json.loads(p.read_text(encoding="utf-8"))
    return None, None, None


def stage_table(split):
    out = {}
    for name in ("B0", "ALL"):
        p = ROOT / "runs" / f"{name}-{split}-r0.csv"
        if p.exists():
            df = pd.read_csv(p)
            n = df["conv_id"].nunique()
            out[name] = df.groupby("stage")["cost_usd"].sum() / n
    return pd.DataFrame(out).fillna(0.0) if out else None


with tab_res:
    split, label, data = load_summary()
    if not data:
        st.info("No results yet. Run `python eval/run_eval.py --split dev --configs B0 ALL`, then reload.")
    else:
        st.markdown(f"**{label}**, {data['repeats']} repeat(s)")
        cf = data["configs"]
        if "B0" in cf and "ALL" in cf:
            def m(c, k):
                v = cf[c][k][0]
                return v
            cols = st.columns(4)
            cols[0].markdown(card("Cost / conversation", f"B0 {fmt(m('B0','cost_per_conv'))}",
                                  f"ALL {fmt(m('ALL','cost_per_conv'))}"), unsafe_allow_html=True)
            cb_, ca_ = m("B0", "cost_per_correct"), m("ALL", "cost_per_correct")
            cols[1].markdown(card("Cost / correct resolution",
                                  f"B0 {fmt(cb_) if cb_ is not None else 'n/a'}",
                                  f"ALL {fmt(ca_) if ca_ is not None else 'n/a'}"), unsafe_allow_html=True)
            cols[2].markdown(card("Conversation accuracy", f"B0 {m('B0','conv_acc'):.2f}",
                                  f"ALL {m('ALL','conv_acc'):.2f}"), unsafe_allow_html=True)
            cols[3].markdown(card("Cache hit / escalation", f"{m('ALL','cache_hit_rate'):.2f}",
                                  f"escalation {m('ALL','escalation_rate'):.2f}"), unsafe_allow_html=True)
        rows = []
        for name, s in cf.items():
            rows.append({"config": name, **{k: (f"{v[0]:.6f}" if "cost" in k and v[0] is not None else
                                                 f"{v[0]:.3f} ± {v[1]:.3f}" if v[0] is not None and v[1] is not None else "n/a")
                                             for k, v in s.items() if k not in ("n_conv", "n_turns")}})
        st.dataframe(pd.DataFrame(rows).set_index("config"), width="stretch")
        g1, g2 = st.columns(2)
        cost_df = pd.DataFrame({"cost_per_conv": {n: s["cost_per_conv"][0] for n, s in cf.items()}})
        acc_df = pd.DataFrame({"conv_acc": {n: s["conv_acc"][0] for n, s in cf.items()}})
        g1.markdown("**Cost per conversation (USD)**")
        g1.bar_chart(cost_df)
        g2.markdown("**Conversation accuracy**")
        g2.bar_chart(acc_df)
        stg = stage_table(split)
        if stg is not None:
            st.markdown("**Serving cost by stage, per conversation (excludes ingestion and infrastructure shares)**")
            st.bar_chart(stg)
        st.caption("Local compute costed with Method A (electricity + hardware amortization). Both model tiers are local. "
                   "Numbers come from runs/summary_*.json written by the evaluation harness.")

# ---------------------------------------------------------------- how it works
with tab_how:
    st.graphviz_chart("""
    digraph G { rankdir=LR; bgcolor="transparent"; node [shape=box, style="rounded,filled", fillcolor="#15151c",
      color="#3a3a46", fontcolor="#f3f3f5", fontname="Helvetica"]; edge [color="#9a9aa6"];
      msg [label="Employee message"]; guard [label="Guard + slot memory\\n(0 model calls)"];
      clar [label="Missing grade or tier?\\nrule-based question", fillcolor="#1f2a1f"];
      cache [label="Slot-gated cache", fillcolor="#1f2a1f"]; rag [label="Adaptive retrieval\\n+ conditional rerank", fillcolor="#2a2410"];
      small [label="Small local model", fillcolor="#2a1414"]; ok [label="Grounded?", shape=diamond];
      large [label="Large local model\\n(escalation)", fillcolor="#2a1414"]; ans [label="Answer + ledger row"];
      msg -> guard -> clar; guard -> cache [label="slots known"]; cache -> ans [label="hit"];
      cache -> rag [label="miss"]; rag -> small -> ok; ok -> ans [label="yes"]; ok -> large [label="no"]; large -> ans; }
    """)
    st.markdown("""
| Lever | What it does | Guard against |
|---|---|---|
| Slot-gated cache | reuses an answer only when category, grade, tier and policy version match | wrong-grade answers |
| Adaptive retrieval | fewer chunks and skipped rerank when the match is clear | missed chunks |
| Slot + summary memory | sends slots and the last turns instead of the whole history; asks for missing slots by rule | lost slot values |
| Cascade | small local model first, larger local model only if the answer is not grounded | too many escalations |
""")
```

### `eval/run_eval.py`  *(replaces C; also writes `runs/summary_<split>.json` for the UI and landing page)*

```python
"""Usage:
  python eval/run_eval.py --split dev --configs B0 ALL --repeats 1
  python eval/run_eval.py --split heldout --confirm-heldout --configs B0 ALL --repeats 3
"""
import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from galent.evalkit import markdown_table, run_experiment, summarize  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--split", default="dev", choices=["dev", "heldout", "all"])
ap.add_argument("--configs", nargs="+", default=["B0", "ALL"])
ap.add_argument("--repeats", type=int, default=1)
ap.add_argument("--tests", default="data/tests.jsonl")
ap.add_argument("--max-hosted-calls", type=int, default=None)
ap.add_argument("--confirm-heldout", action="store_true",
                help="required for the held-out split: freeze configs first, look once")
a = ap.parse_args()
if a.split in ("heldout", "all") and not a.confirm_heldout:
    sys.exit("Held-out split needs --confirm-heldout. Freeze your configs and thresholds first.")

summaries = {}
for name in a.configs:
    summaries[name] = summarize(run_experiment(name, a.tests, a.split, a.repeats,
                                               max_hosted_calls=a.max_hosted_calls))
print(markdown_table(summaries))


def clean(v):
    return v if math.isfinite(v) else None      # JSON has no Infinity (cost/correct is inf when 0 correct)


Path("runs").mkdir(exist_ok=True)
import os  # noqa: E402
payload = {"split": a.split, "repeats": a.repeats,
           "assumptions_file": os.environ.get("GALENT_ASSUMPTIONS") or "configs/assumptions.yaml",
           "configs": {n: {k: [clean(v[0]), clean(v[1])] for k, v in s.items()} for n, s in summaries.items()}}
Path(f"runs/summary_{a.split}.json").write_text(json.dumps(payload, indent=1), encoding="utf-8")
print(f"wrote runs/summary_{a.split}.json")
```

### `eval/export_results.py`  *(feeds the landing page; copies measured numbers only)*

```python
"""Usage: python eval/export_results.py   -> writes app/landing/results.json
Prefers the held-out summary; falls back to dev and says so. Never invents a number."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for split in ("heldout", "dev"):
    p = ROOT / "runs" / f"summary_{split}.json"
    if p.exists():
        data = json.loads(p.read_text(encoding="utf-8"))
        if data.get("assumptions_file") != "configs/assumptions.yaml":
            raise SystemExit(f"{p.name} was produced with {data.get('assumptions_file')} (dev-wiring). "
                             "Re-run on the headline machine with GALENT_ASSUMPTIONS unset.")
        data["label"] = "held-out" if split == "heldout" else "dev (tuning set, not a final result)"
        out = ROOT / "app" / "landing" / "results.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(data, indent=1), encoding="utf-8")
        print(f"wrote {out} from {p.name}")
        break
else:
    raise SystemExit("No runs/summary_*.json found. Run eval/run_eval.py first.")
```

### `app/landing/index.html`  *(single file, no CDN, no build)*

Serve with `python -m http.server 8000 -d app/landing`, open `http://localhost:8000`. Edit the `DEMO` array to match your fact sheet. Numbers appear only when `results.json` exists.

```html
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ScopeWise | Know what every HR conversation costs</title>
<style>
:root{--bg:#0b0b0f;--surface:#15151c;--line:#26262f;--text:#f3f3f5;--muted:#9a9aa6;--red:#e53935;--amber:#f59e0b;--purple:#8b5cf6;--green:#22c55e}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--text);font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;line-height:1.55;overflow-x:hidden}
.glow{position:fixed;border-radius:50%;filter:blur(90px);opacity:.35;z-index:-1;pointer-events:none}
.g1{width:520px;height:520px;background:#b7791f;top:-160px;right:-120px}.g2{width:420px;height:420px;background:#6b21a8;bottom:-120px;left:-120px}
nav{display:flex;justify-content:space-between;align-items:center;padding:18px 6vw;position:sticky;top:0;background:rgba(11,11,15,.8);backdrop-filter:blur(8px);border-bottom:1px solid var(--line);z-index:5}
.logo{font-weight:800;letter-spacing:.02em}.logo b{color:var(--red)}
nav a{color:var(--muted);text-decoration:none;margin-left:22px;font-size:.92rem}nav a:hover{color:var(--text)}
section{padding:84px 6vw;max-width:1200px;margin:0 auto}
h1{font-size:clamp(2.2rem,5vw,3.8rem);line-height:1.08;margin:0 0 16px;letter-spacing:-.02em}
h1 em{font-style:normal;color:var(--red)}h2{font-size:clamp(1.6rem,3vw,2.2rem);margin:0 0 10px;letter-spacing:-.01em}
.lead{color:var(--muted);font-size:1.1rem;max-width:640px}.eyebrow{color:var(--muted);letter-spacing:.14em;text-transform:uppercase;font-size:.75rem;margin-bottom:12px}
.hero{display:grid;grid-template-columns:1.05fr 1fr;gap:44px;align-items:center;padding-top:64px}
.btn{display:inline-block;margin:20px 12px 0 0;padding:12px 22px;border-radius:10px;background:var(--red);color:#fff;text-decoration:none;font-weight:600}
.btn.ghost{background:transparent;border:1px solid var(--line);color:var(--text)}
.phone{background:var(--surface);border:1px solid var(--line);border-radius:18px;padding:16px;min-height:420px;box-shadow:0 30px 80px rgba(0,0,0,.5)}
.bar{display:flex;gap:6px;margin-bottom:12px}.bar i{width:10px;height:10px;border-radius:50%;background:#333}
.msg{max-width:88%;padding:10px 14px;border-radius:14px;margin:8px 0;font-size:.93rem;opacity:0;transform:translateY(8px);animation:in .4s forwards}
.msg.u{background:#23232d;margin-left:auto}.msg.a{background:#1d1a24;border:1px solid var(--line)}
.tags{margin-top:6px}.chip{display:inline-block;padding:1px 9px;border-radius:999px;font-size:.72rem;border:1px solid #333;margin:3px 6px 0 0}
.chip.green{border-color:var(--green);color:#86efac}.chip.amber{border-color:var(--amber);color:#fcd34d}.chip.red{border-color:var(--red);color:#ff8a80}
@keyframes in{to{opacity:1;transform:none}}
.grid{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));margin-top:28px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:20px}
.card h3{margin:0 0 6px;font-size:1.05rem}.card p{margin:0;color:var(--muted);font-size:.93rem}
.num{color:var(--red);font-weight:800;font-size:.8rem;letter-spacing:.1em}
.stages{display:flex;flex-wrap:wrap;gap:10px;margin-top:22px}.stages span{padding:8px 14px;border-radius:10px;border:1px solid var(--line);background:var(--surface);font-size:.9rem}
.stages .seen{border-color:var(--red);color:#ff8a80}
.flow{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:26px}.flow div{padding:10px 14px;border-radius:10px;background:var(--surface);border:1px solid var(--line);font-size:.88rem}
.flow .llm{border-color:var(--red)}.flow .free{border-color:var(--green)}.flow b{color:var(--muted)}
.kpis{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));margin-top:26px}
.kpi{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:22px}.kpi .v{font-size:1.9rem;font-weight:800}.kpi .l{color:var(--muted);font-size:.8rem;letter-spacing:.08em;text-transform:uppercase}.kpi .s{color:var(--muted);font-size:.82rem}
.note{color:var(--muted);font-size:.85rem;margin-top:16px}
.reveal{opacity:0;transform:translateY(18px);transition:.6s}.reveal.on{opacity:1;transform:none}
footer{padding:50px 6vw;border-top:1px solid var(--line);color:var(--muted);text-align:center;font-size:.9rem}
@media(max-width:860px){.hero{grid-template-columns:1fr}nav a{display:none}}
@media(prefers-reduced-motion:reduce){.msg{animation:none;opacity:1;transform:none}.reveal{opacity:1;transform:none;transition:none}}
</style>
</head>
<body>
<div class="glow g1"></div><div class="glow g2"></div>
<nav><div class="logo">Scope<b>Wise</b></div><div><a href="#problem">Problem</a><a href="#how">How it works</a><a href="#levers">Levers</a><a href="#proof">Proof</a><a href="#team">Team</a></div></nav>

<section class="hero">
  <div>
    <div class="eyebrow">Galent PS 01 · Code Red 2026 · Startup Track</div>
    <h1>Know what every HR conversation <em>really</em> costs.</h1>
    <p class="lead">A multi-turn reimbursement assistant that answers from your own policies, cites its sources, and records the cost of every stage. Cheaper only counts if accuracy holds, so we measure both.</p>
    <a class="btn" href="#proof">See the measured results</a><a class="btn ghost" href="#how">How it works</a>
  </div>
  <div class="phone"><div class="bar"><i></i><i></i><i></i></div><div id="chat"></div></div>
</section>

<section id="problem" class="reveal">
  <div class="eyebrow">The problem</div>
  <h2>The bill you see is not the cost you pay.</h2>
  <p class="lead">Teams watch the LLM invoice. The rest of a conversation's cost stays invisible.</p>
  <div class="stages"><span class="seen">LLM generation</span><span>Embeddings</span><span>Vector search</span><span>Reranking</span><span>Context processing</span><span>Ingestion</span><span>Infrastructure</span></div>
  <p class="note">ScopeWise logs every one of these as a ledger row. Reports only sum ledger rows.</p>
</section>

<section id="how" class="reveal">
  <div class="eyebrow">How a question moves through the system</div>
  <h2>One code path. Every stage priced.</h2>
  <div class="flow">
    <div class="free">Guard + slot memory</div><b>→</b><div class="free">Rule asks for missing grade or tier</div><b>→</b><div class="free">Slot-gated cache</div><b>→</b>
    <div>Adaptive retrieval + rerank</div><b>→</b><div class="llm">Small local model</div><b>→</b><div>Grounded?</div><b>→</b><div class="llm">Larger model only if not</div><b>→</b><div class="free">Answer + ledger</div>
  </div>
  <p class="note">Green = no model call. Red = model compute. Baseline and optimized runs share the same code; only config flags differ.</p>
</section>

<section id="levers" class="reveal">
  <div class="eyebrow">Four cost levers</div>
  <h2>Each one measured on its own.</h2>
  <div class="grid">
    <div class="card"><div class="num">01</div><h3>Slot-gated cache</h3><p>Reuses an answer only when category, grade, city tier and policy version match. A Grade 5 question never gets a Grade 3 answer.</p></div>
    <div class="card"><div class="num">02</div><h3>Adaptive retrieval</h3><p>Fewer chunks, and reranking only when the match is unclear.</p></div>
    <div class="card"><div class="num">03</div><h3>Slot + summary memory</h3><p>Sends known facts and recent turns, not the whole history. Missing details are asked for by rule, with zero model calls.</p></div>
    <div class="card"><div class="num">04</div><h3>Cascade</h3><p>A small local model answers first. A larger model steps in only when the answer is not grounded in the cited policy.</p></div>
  </div>
</section>

<section id="proof" class="reveal">
  <div class="eyebrow">Proof</div>
  <h2>Measured, not promised.</h2>
  <p class="lead" id="proofLead">Results pending: they appear here only after the evaluation harness has produced them.</p>
  <div class="kpis" id="kpis"></div>
  <p class="note" id="proofNote">Cost = electricity + hardware amortization for local compute, plus ingestion and infrastructure shares. Both model tiers run locally.</p>
</section>

<section class="reveal">
  <div class="eyebrow">Privacy-aware and honest</div>
  <h2>What this prototype is, and is not.</h2>
  <div class="grid">
    <div class="card"><h3>Privacy-aware by design</h3><p>PII is redacted before any model call; raw messages are never stored in history. We make no compliance or certification claims.</p></div>
    <div class="card"><h3>Pre-set honesty</h3><p>The accuracy tolerance is written before the held-out run, and the held-out set is looked at once.</p></div>
    <div class="card"><h3>Known limits</h3><p>Small test set, fictional company policies, cache savings depend on how repetitive traffic is, no live HR-system integration.</p></div>
  </div>
</section>

<section id="team" class="reveal">
  <div class="eyebrow">Team cache hit</div>
  <h2>Abhigyan · Shubh Jain · Abhigyan Shukla · Suha Kashish</h2>
  <p class="lead">BMSIT&amp;M · Code Red 2026 · Galent PS 01</p>
</section>
<footer>ScopeWise prototype. Figures on this page are loaded from the evaluation harness output, never typed by hand.</footer>

<script>
// ---- animated demo: EDIT text to match your fact sheet. Chips are qualitative; no money figures are typed here.
const DEMO=[
 {u:"What's my daily meal limit?",a:"Which grade are you, and which city tier?",chips:[["0 model calls","green"],["asked by rule","green"]]},
 {u:"Grade 3, Tier 1.",a:"Your daily meal limit is Rs.800. [meals-001]",chips:[["local small model","amber"],["cited source","green"]]},
 {u:"How much can a Grade 3 claim for food in a Tier 1 city?",a:"Rs.800 per day. [meals-001]",chips:[["cache hit","green"],["0 model calls","green"]]},
 {u:"Same question, but I'm Grade 5.",a:"Your limit is higher. See the Grade 4 to 5 row. [meals-001]",chips:[["slot changed: cache miss","red"],["fresh grounded answer","amber"]]}
];
const chat=document.getElementById("chat");
function bubble(cls,text,chips){const d=document.createElement("div");d.className="msg "+cls;d.textContent=text;
 if(chips){const t=document.createElement("div");t.className="tags";chips.forEach(c=>{const s=document.createElement("span");s.className="chip "+c[1];s.textContent=c[0];t.appendChild(s)});d.appendChild(t)}
 chat.appendChild(d)}
const reduce=matchMedia("(prefers-reduced-motion: reduce)").matches;
async function play(){const wait=ms=>new Promise(r=>setTimeout(r,reduce?0:ms));
 for(;;){chat.innerHTML="";for(const t of DEMO){bubble("u",t.u);await wait(900);bubble("a",t.a,t.chips);await wait(1900)}await wait(3500)}}
play();
// ---- proof numbers: only from results.json
const fmt=x=>x==null?"n/a":"$"+Number(x).toFixed(6);
fetch("results.json").then(r=>{if(!r.ok)throw 0;return r.json()}).then(d=>{
 const B=d.configs.B0,A=d.configs.ALL;if(!B||!A)throw 0;
 document.getElementById("proofLead").textContent="Baseline (B0) vs all optimizations (ALL), measured on the "+d.label+" set, "+d.repeats+" repeat(s).";
 const saving=B.cost_per_conv[0]>0?(1-A.cost_per_conv[0]/B.cost_per_conv[0])*100:null;
 const k=[["Cost / conversation","ALL "+fmt(A.cost_per_conv[0]),"B0 "+fmt(B.cost_per_conv[0])],
  ["Cost / correct resolution","ALL "+fmt(A.cost_per_correct[0]),"B0 "+fmt(B.cost_per_correct[0])],
  ["Conversation accuracy","ALL "+A.conv_acc[0].toFixed(2),"B0 "+B.conv_acc[0].toFixed(2)],
  ["Change in cost per conversation",saving==null?"n/a":(saving>=0?"-":"+")+Math.abs(saving).toFixed(0)+"%","ALL vs B0, same test set"]];
 document.getElementById("kpis").innerHTML=k.map(x=>`<div class="kpi"><div class="l">${x[0]}</div><div class="v">${x[1]}</div><div class="s">${x[2]}</div></div>`).join("");
}).catch(()=>{document.getElementById("kpis").innerHTML=`<div class="kpi"><div class="l">Status</div><div class="v">Pending</div><div class="s">no measured results yet</div></div>`});
// ---- reveal on scroll
const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting)e.target.classList.add("on")}),{threshold:.12});
document.querySelectorAll(".reveal").forEach(el=>io.observe(el));
</script>
</body>
</html>
```
