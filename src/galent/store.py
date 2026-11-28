
"""Tiny in-memory vector store using cosine similarity on normalized vectors."""

import numpy as np


class VectorStore:
    def __init__(self):
        self.vecs = None
        self.meta = []

    def add(self, vecs, metas):
        self.vecs = (
            vecs if self.vecs is None
            else np.vstack([self.vecs, vecs])
        )
        self.meta.extend(metas)

    def search(self, qvec, k):
        if self.vecs is None or len(self.meta) == 0:
            return []

        similarities = self.vecs @ qvec
        indices = np.argsort(-similarities)[:k]

        return [
            (float(similarities[i]), self.meta[i])
            for i in indices
        ]
