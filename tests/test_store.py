
import numpy as np
from galent.store import VectorStore


def test_add_and_search():
    store = VectorStore()

    vectors = np.array([
        [1.0, 0.0],
        [0.0, 1.0],
        [0.7, 0.7]
    ])

    metadata = [
        {"id": "policy-001", "text": "Meal allowance"},
        {"id": "policy-002", "text": "Travel allowance"},
        {"id": "policy-003", "text": "General allowance"}
    ]

    store.add(vectors, metadata)

    results = store.search(np.array([1.0, 0.0]), 2)

    assert len(results) == 2
    assert results[0][1]["id"] == "policy-001"


def test_empty_store():
    store = VectorStore()

    results = store.search(np.array([1.0, 0.0]), 2)

    assert results == []


def test_add_multiple_batches():
    store = VectorStore()

    store.add(
        np.array([[1.0, 0.0]]),
        [{"id": "policy-001"}]
    )

    store.add(
        np.array([[0.0, 1.0]]),
        [{"id": "policy-002"}]
    )

    assert len(store.meta) == 2
    assert store.vecs.shape == (2, 2)
