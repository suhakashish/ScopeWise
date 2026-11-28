"""Tag-first cascade router for cost-efficient LLM calls."""

from .grounding import grounded, parse_tag
from .llm import llm


def cascade(messages, system, chunks, slots, user_text, conf, cfg, ledger):
    """Try the small model first; escalate only when grounding fails."""

    small = llm(
        messages,
        "small",
        ledger,
        system=system,
        stage="llm_generate"
    )

    behavior, body = parse_tag(small.text)

    # Clarification, refusal and handoff do not need escalation.
    if behavior != "answer":
        return small.text, False, f"non_answer:{behavior}"

    # Check the answer against retrieved policy excerpts.
    allowed_text = " ".join([
        str(slots),
        str(user_text)
    ])

    with ledger.timed(
        "grounding_check",
        watts_key="cpu_watts"
    ) as box:
        ok = grounded(body, chunks, allowed_text)
        reason = "grounded" if ok else "grounding_failed"
        box["note"] = reason

    if ok:
        return small.text, False, reason

    # Escalate only if the small model's answer is not grounded.
    big = llm(
        messages,
        "large",
        ledger,
        system=system,
        stage="escalation_llm"
    )

    return big.text, True, reason