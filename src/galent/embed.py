
"""Embedding model and reranker, loaded once and shared."""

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
            from sentence_transformers import SentenceTransformer

            name = config.require(
                config.load("models")["embedder"]["name"],
                "models.yaml:embedder.name"
            )
            self.model = SentenceTransformer(name)

    def encode(self, texts):
        if self.fake:
            return np.array(
                [_hash_vec(text) for text in texts],
                dtype="float32"
            )

        return self.model.encode(
            texts,
            normalize_embeddings=True,
            convert_to_numpy=True
        ).astype("float32")


class Reranker:
    def __init__(self):
        self.fake = os.environ.get("GALENT_FAKE_MODELS") == "1"

        if not self.fake:
            from sentence_transformers import CrossEncoder

            name = config.require(
                config.load("models")["reranker"]["name"],
                "models.yaml:reranker.name"
            )
            self.model = CrossEncoder(name)

    def score(self, query, docs):
        if self.fake:
            query_tokens = set(_tokens(query))

            return [
                len(query_tokens & set(_tokens(doc)))
                / (len(query_tokens) or 1)
                for doc in docs
            ]

        return [
            float(score)
            for score in self.model.predict(
                [(query, doc) for doc in docs]
            )
        ]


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