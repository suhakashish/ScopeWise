
import numpy as np

from galent.embed import Embedder, Reranker


def test_fake_embedding_shape(monkeypatch):
    monkeypatch.setenv("GALENT_FAKE_MODELS", "1")

    embedder = Embedder()
    vectors = embedder.encode(["meal allowance", "travel allowance"])

    assert vectors.shape == (2, 256)


def test_fake_embeddings_are_normalized(monkeypatch):
    monkeypatch.setenv("GALENT_FAKE_MODELS", "1")

    embedder = Embedder()
    vectors = embedder.encode(["meal allowance"])

    assert np.isclose(np.linalg.norm(vectors[0]), 1.0)


def test_fake_reranker(monkeypatch):
    monkeypatch.setenv("GALENT_FAKE_MODELS", "1")

    reranker = Reranker()
    scores = reranker.score(
        "meal allowance",
        ["meal allowance is 800", "travel reimbursement"]
    )

    assert len(scores) == 2
    assert scores[0] > scores[1]
