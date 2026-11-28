
import numpy as np
from galent.cache import SemanticCache


def test_store_and_lookup():
    cache = SemanticCache()
    vector = np.array([1.0, 0.0])

    cache.store(
        vector, ("meal", "5"), "v1",
        "Meal allowance is 800.", ["policy-001"]
    )

    result = cache.lookup(vector, ("meal", "5"), "v1", 0.9)

    assert result is not None
    assert result["text"] == "Meal allowance is 800."


def test_reject_different_signature():
    cache = SemanticCache()
    vector = np.array([1.0, 0.0])

    cache.store(vector, ("meal", "5"), "v1", "Answer", [])

    result = cache.lookup(vector, ("meal", "3"), "v1", 0.9)

    assert result is None


def test_reject_different_policy_version():
    cache = SemanticCache()
    vector = np.array([1.0, 0.0])

    cache.store(vector, ("meal", "5"), "v1", "Answer", [])

    result = cache.lookup(vector, ("meal", "5"), "v2", 0.9)

    assert result is None


def test_reject_low_similarity():
    cache = SemanticCache()
    stored_vector = np.array([1.0, 0.0])
    query_vector = np.array([0.0, 1.0])

    cache.store(stored_vector, ("meal", "5"), "v1", "Answer", [])

    result = cache.lookup(query_vector, ("meal", "5"), "v1", 0.9)

    assert result is None
