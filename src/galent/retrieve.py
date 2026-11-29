
"""Vector search with adaptive-k and conditional reranking."""

from . import config


def search_and_rank(qvec, qtext, store, reranker, ledger, cfg):
    with ledger.timed("vector_search", watts_key="cpu_watts"):
        hits = store.search(qvec, cfg.k)

    top = hits[0][0] if hits else 0.0
    confident = top >= cfg.sim_floor

    if cfg.adaptive_k and confident:
        hits = hits[:cfg.k_small]

    margin_small = (
        len(hits) > 1
        and (hits[0][0] - hits[1][0]) < cfg.margin_floor
    )

    do_rerank = (
        cfg.rerank == "always"
        or not confident
        or margin_small
    )

    chunks = [
        dict(metadata, score=score)
        for score, metadata in hits
    ]

    if do_rerank and chunks:
        with ledger.timed("rerank", watts_key=config.watts_key_for("reranker")):
            scores = reranker.score(
                qtext,
                [chunk["text"] for chunk in chunks]
            )

        chunks = [
            chunk
            for _, chunk in sorted(
                zip(scores, chunks),
                key=lambda item: -item[0]
            )
        ]

    return chunks[:cfg.n_keep], do_rerank
