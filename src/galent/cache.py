
"""Semantic cache gated by slot signature and policy version."""

import numpy as np


class SemanticCache:
    def __init__(self):
        self.items = []

    def lookup(self, qvec, sig, version, thr):
        best, best_s = None, thr

        for item in self.items:
            # Never reuse an answer from a different context or policy version.
            if item["sig"] != sig or item["version"] != version:
                continue

            score = float(np.dot(item["vec"], qvec))

            if score >= best_s:
                best, best_s = item, score

        return best

    def store(self, qvec, sig, version, text, ids):
        self.items.append({
            "vec": qvec,
            "sig": sig,
            "version": version,
            "text": text,
            "ids": ids
        })
