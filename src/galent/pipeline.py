
"""One conversation turn. B0 and ALL use the same code path."""

import re
import time
from dataclasses import dataclass, field, replace

from . import config
from .cache import SemanticCache
from .grounding import grounded, parse_tag
from .llm import llm
from .retrieve import search_and_rank


SYSTEM = """You are an HR reimbursement assistant for Northwind Ltd, a fictional company.
Answer ONLY from the policy excerpts provided. Start your reply with exactly one tag:
[ANSWER] answer concisely and cite every fact with the excerpt id in square brackets, e.g. [10_meals-001].
[CLARIFY] ask ONE short question when a needed detail (such as grade or city tier) is missing for a grade- or tier-based allowance, instead of listing all grades.
[REFUSE] say the policy excerpts do not cover it. Never guess.
[HANDOFF] for grievances, harassment or disputes about rejected claims,
tell the user to contact HR.
Note: G1-G5 means Grade 1-5. You explain policy. You never approve or reject a claim."""

REDACT = [
    (re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), "[PAN]"),
    (re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b"), "[ID_NUMBER]"),
    (re.compile(r"\b\d{10}\b"), "[PHONE]"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "[EMAIL]")
]


def redact(text):
    for pattern, tag in REDACT:
        text = pattern.sub(tag, text)
    return text


@dataclass(frozen=True)
class Cfg:
    name: str
    k: int = 8
    n_keep: int = 5
    adaptive_k: bool = False
    k_small: int = 3
    sim_floor: float = 0.55
    rerank: str = "always"
    margin_floor: float = 0.05
    use_cache: bool = False
    cache_thr: float = 0.92
    det_clarify: bool = False
    compress: bool = False
    cascade: bool = False


B0 = Cfg("B0")

CONFIGS = {
    "B0": B0,
    "C1": replace(B0, name="C1", use_cache=True),
    "C2": replace(
        B0, name="C2",
        adaptive_k=True,
        rerank="conditional"
    ),
    "C3": replace(
        B0, name="C3",
        compress=True,
        det_clarify=True
    ),
    "C4": replace(B0, name="C4", cascade=True)
}

CONFIGS["ALL"] = replace(
    B0,
    name="ALL",
    use_cache=True,
    adaptive_k=True,
    rerank="conditional",
    compress=True,
    det_clarify=True,
    cascade=True
)


@dataclass
class TurnResult:
    text: str
    behavior: str
    tier: str
    cache_hit: bool
    cost_usd: float
    latency_s: float
    chunk_ids: list = field(default_factory=list)


class Pipeline:
    def __init__(self, cfg, store, version, emb, reranker, ledger):
        self.cfg = cfg
        self.store = store
        self.version = version
        self.emb = emb
        self.rer = reranker
        self.L = ledger
        self.cache = SemanticCache()

    @staticmethod
    def _query(msg, conv):
        category = conv.category
        return (
            f"{category}: {msg}"
            if category and category not in msg.lower()
            else msg
        )

    def _finish(
        self, conv, msg, behavior, text,
        n0, t0, tier, cache_hit=False, ids=()
    ):
        # Store sanitized user text, never the original raw message.
        conv.add("user", msg)
        conv.add("assistant", text)

        return TurnResult(
            text,
            behavior,
            tier,
            cache_hit,
            self.L.total(n0),
            time.perf_counter() - t0,
            list(ids)
        )

    def turn(self, conv, user_msg):
        L = self.L
        cfg = self.cfg

        L.set_ctx(conv.id, len(conv.turns) // 2)
        n0 = len(L.rows)
        t0 = time.perf_counter()

        with L.timed("guard_in", watts_key="cpu_watts"):
            msg = redact(user_msg)

        with L.timed("memory_update", watts_key="cpu_watts"):
            conv.update_slots(msg)

        if cfg.det_clarify and conv.missing():
            return self._finish(
                conv, msg, "clarify",
                conv.clarify_text(),
                n0, t0, "rule"
            )

        qtext = self._query(msg, conv)

        with L.timed("embed_query", watts_key=config.watts_key_for("embedder")):
            qvec = self.emb.encode([qtext])[0]

        sig = conv.signature()

        if cfg.use_cache:
            with L.timed(
                "cache_lookup",
                watts_key="cpu_watts"
            ) as box:
                hit = self.cache.lookup(
                    qvec, sig, self.version, cfg.cache_thr
                )
                box["cache_hit"] = hit is not None

            if hit:
                return self._finish(
                    conv, msg, "answer",
                    hit["text"],
                    n0, t0, "cache",
                    True, hit["ids"]
                )

        chunks, _ = search_and_rank(
            qvec, qtext, self.store,
            self.rer, L, cfg
        )

        context = "\n".join(
            f"[{chunk['id']}] {chunk['text']}"
            for chunk in chunks
        )

        facts = (
            f"Known user facts: {conv.known_facts()}\n\n"
            if cfg.compress and conv.slots
            else ""
        )

        user_prompt = (
            f"Policy excerpts:\n{context}\n\n"
            f"{facts}Question: {msg}"
        )

        messages = conv.history(cfg.compress) + [
            {"role": "user", "content": user_prompt}
        ]

        allowed = msg + " " + " ".join(conv.slots.values())

        if cfg.cascade:
            small_result = llm(
                messages,
                "small",
                L,
                system=SYSTEM,
                stage="llm_generate"
            )

            behavior, text = parse_tag(small_result.text)
            tier = "small"

            if behavior == "answer" and not grounded(
                text, chunks, allowed
            ):
                large_result = llm(
                    messages,
                    "large",
                    L,
                    system=SYSTEM,
                    stage="escalation_llm"
                )

                behavior, text = parse_tag(large_result.text)
                tier = "large(escalated)"

        else:
            large_result = llm(
                messages,
                "large",
                L,
                system=SYSTEM,
                stage="llm_generate"
            )

            behavior, text = parse_tag(large_result.text)
            tier = "large"

        ids = [chunk["id"] for chunk in chunks]

        if (
            cfg.use_cache
            and behavior == "answer"
            and grounded(text, chunks, allowed)
        ):
            self.cache.store(
                qvec, sig, self.version, text, ids
            )

        return self._finish(
            conv, msg, behavior, text,
            n0, t0, tier, False, ids
        )