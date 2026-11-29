
"""Chunk markdown policies, embed them, and build the vector index."""

import hashlib
import re
from pathlib import Path

from . import config
from .store import VectorStore


def chunk_markdown(text, doc, max_words=140):
    doc_id = re.sub(
        r"[^a-z0-9_]+", "_", doc.lower()
    ).strip("_")

    sections = []
    title = doc
    buf = []

    for line in text.splitlines():
        if line.startswith("#"):
            if buf:
                sections.append((title, "\n".join(buf)))

            title = line.lstrip("#").strip()
            buf = []
        else:
            buf.append(line)

    if buf:
        sections.append((title, "\n".join(buf)))

    chunks = []
    n = 0

    for title, body in sections:
        paragraphs = [
            p for p in body.split("\n\n") if p.strip()
        ]

        current = []
        words = 0

        for para in paragraphs + [None]:
            if para is None or (
                current and words + len(para.split()) > max_words
            ):
                if current:
                    n += 1
                    chunks.append({
                        "id": f"{doc_id}-{n:03d}",
                        "doc": doc,
                        "section": title,
                        "text": f"{title}: " + "\n".join(current)
                    })

                current = []
                words = 0

            if para is not None:
                current.append(
                    "\n".join(line.strip() for line in para.splitlines())
                )
                words += len(para.split())

    return chunks


def build_index(policy_dir, emb, ledger):
    ledger.set_ctx("ingest", 0)

    chunks = []
    blob = []

    for path in sorted(Path(policy_dir).glob("*.md")):
        text = path.read_text(encoding="utf-8")
        blob.append(text)
        chunks += chunk_markdown(text, path.stem)

    if not chunks:
        raise RuntimeError(
            f"No policy chunks found in {policy_dir}"
        )

    version = hashlib.sha1(
        "".join(blob).encode()
    ).hexdigest()[:8]

    with ledger.timed("embed_ingest", watts_key=config.watts_key_for("embedder")):
        vectors = emb.encode([chunk["text"] for chunk in chunks])

    store = VectorStore()

    with ledger.timed("vector_index", watts_key="cpu_watts"):
        store.add(vectors, chunks)

    return store, version
