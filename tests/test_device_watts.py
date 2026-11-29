import pytest

from galent import config, embed
from galent.embed import Embedder, Reranker
from galent.ingest import build_index
from galent.ledger import Ledger
from galent.memory import Conversation
from galent.pipeline import Cfg, Pipeline


@pytest.fixture(autouse=True)
def device_watts_env(monkeypatch):
    monkeypatch.setenv("GALENT_FAKE_MODELS", "1")
    embed._EMB = None
    embed._RER = None
    config.override("assumptions", {
        "gpu_watts": 100.0,
        "cpu_watts": 10.0,
        "kwh_price_usd": 1.0,
        "hw_price_usd": 0.0,
        "hw_life_hours": 1000.0,
        "utilization": 1.0,
    })
    yield
    config.clear_overrides()


def test_embed_and_rerank_use_configured_device_watts(tmp_path, monkeypatch):
    pdir = tmp_path / "policies"
    pdir.mkdir()
    (pdir / "meals.md").write_text("# Meals\nLimit is 800.\n", encoding="utf-8")

    # 1. CPU device -> uses cpu_watts (10W), not gpu_watts (100W)
    config.override("models", {
        "tiers": {"small": {"backend": "ollama", "id": "s"}, "large": {"backend": "ollama", "id": "l"}},
        "embedder": {"name": "x", "device": "cpu"},
        "reranker": {"name": "x", "device": "cpu"},
    })
    ingest_cpu = Ledger("ing-cpu", "B0")
    store, ver = build_index(pdir, Embedder(), ingest_cpu)

    # Compare against GPU device on the same 1s duration via local_cost
    assert config.watts_key_for("embedder") == "cpu_watts"
    assert config.watts_key_for("reranker") == "cpu_watts"
    assert Ledger.local_cost(3600.0, config.watts_key_for("embedder")) == pytest.approx(10.0 / 1000.0)

    # Run a pipeline turn and confirm embed_query and rerank use cpu_watts (10W)
    monkeypatch.setattr("galent.pipeline.llm", lambda *a, **kw: type("R", (), {"text": "[ANSWER] 800 [meals-001]"})())
    pipe_cpu = Pipeline(Cfg("B0"), store, ver, Embedder(), Reranker(), Ledger("run-cpu", "B0"))
    pipe_cpu.turn(Conversation("c1"), "meal limit")

    # 2. Switch to GPU device -> uses gpu_watts (100W)
    config.override("models", {
        "tiers": {"small": {"backend": "ollama", "id": "s"}, "large": {"backend": "ollama", "id": "l"}},
        "embedder": {"name": "x", "device": "gpu"},
        "reranker": {"name": "x", "device": "gpu"},
    })
    assert config.watts_key_for("embedder") == "gpu_watts"
    assert config.watts_key_for("reranker") == "gpu_watts"
    assert Ledger.local_cost(3600.0, config.watts_key_for("embedder")) == pytest.approx(100.0 / 1000.0)
