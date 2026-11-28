
from contextlib import contextmanager
from types import SimpleNamespace

from galent.retrieve import search_and_rank


class FakeLedger:
    @contextmanager
    def timed(self, *args, **kwargs):
        yield


class FakeStore:
    def search(self, qvec, k):
        return [
            (0.95, {"id": "policy-001", "text": "Meal allowance"}),
            (0.70, {"id": "policy-002", "text": "Travel allowance"})
        ][:k]


class FakeReranker:
    def score(self, query, texts):
        return [0.5, 0.9]


def test_confident_search_skips_reranking():
    cfg = SimpleNamespace(
        k=5,
        sim_floor=0.8,
        adaptive_k=False,
        margin_floor=0.1,
        rerank="conditional",
        n_keep=2
    )

    chunks, reranked = search_and_rank(
        [1.0, 0.0],
        "meal allowance",
        FakeStore(),
        FakeReranker(),
        FakeLedger(),
        cfg
    )

    assert reranked is False
    assert chunks[0]["id"] == "policy-001"


def test_low_confidence_triggers_reranking():
    cfg = SimpleNamespace(
        k=5,
        sim_floor=0.99,
        adaptive_k=False,
        margin_floor=0.1,
        rerank="conditional",
        n_keep=2
    )

    chunks, reranked = search_and_rank(
        [1.0, 0.0],
        "meal allowance",
        FakeStore(),
        FakeReranker(),
        FakeLedger(),
        cfg
    )

    assert reranked is True
    assert chunks[0]["id"] == "policy-002"


def test_adaptive_k_reduces_results():
    cfg = SimpleNamespace(
        k=5,
        sim_floor=0.8,
        adaptive_k=True,
        k_small=1,
        margin_floor=0.1,
        rerank="conditional",
        n_keep=2
    )

    chunks, reranked = search_and_rank(
        [1.0, 0.0],
        "meal allowance",
        FakeStore(),
        FakeReranker(),
        FakeLedger(),
        cfg
    )

    assert len(chunks) == 1
    assert reranked is False
