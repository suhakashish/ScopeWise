
"""ONNX-based embedding and reranking. No PyTorch required."""

import hashlib
import os
import re

import numpy as np
from . import config

_EMB = None
_RER = None
FAKE_DIM = 256


def _tokens(text):
    return re.findall(r"\w+", text.lower())


def _hash_vec(text):
    """Test-only stand-in embedding. Never used in real runs."""
    vector = np.zeros(FAKE_DIM, dtype="float32")

    for token in _tokens(text):
        index = int(
            hashlib.md5(token.encode()).hexdigest(), 16
        ) % FAKE_DIM
        vector[index] += 1.0

    norm = np.linalg.norm(vector)
    return vector / norm if norm else vector


class Embedder:
    def __init__(self):
        self.fake = os.environ.get("GALENT_FAKE_MODELS") == "1"

        if not self.fake:
            from fastembed import TextEmbedding

            name = config.require(
                config.load("models")["embedder"]["name"],
                "models.yaml:embedder.name"
            )
            self.model = TextEmbedding(model_name=name)

    def encode(self, texts):
        if self.fake:
            return np.array(
                [_hash_vec(text) for text in texts],
                dtype="float32"
            )

        vectors = np.asarray(
            list(self.model.embed(texts)),
            dtype="float32"
        )

        # Ensure normalized vectors for cosine similarity.
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        return vectors / np.maximum(norms, 1e-12)


class Reranker:
    def __init__(self):
        self.fake = os.environ.get("GALENT_FAKE_MODELS") == "1"

        if not self.fake:
            from flashrank import Ranker

            name = config.require(
                config.load("models")["reranker"]["name"],
                "models.yaml:reranker.name"
            )
            self.model = Ranker(model_name=name)

    def score(self, query, docs):
        if self.fake:
            query_tokens = set(_tokens(query))

            return [
                len(query_tokens & set(_tokens(doc)))
                / (len(query_tokens) or 1)
                for doc in docs
            ]

        if not docs:
            return []

        from flashrank import RerankRequest

        passages = [
            {"id": i, "text": doc}
            for i, doc in enumerate(docs)
        ]

        request = RerankRequest(
            query=query,
            passages=passages
        )

        ranked = self.model.rerank(request)

        # Restore scores to the original document order.
        scores = [0.0] * len(docs)

        for item in ranked:
            scores[int(item["id"])] = float(item["score"])

        return scores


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
