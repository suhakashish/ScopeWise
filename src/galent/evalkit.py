
"""Scoring, experiment runner and metrics. Every cost figure is a sum of ledger rows."""

import json
import statistics as st
from pathlib import Path

from . import config
from .factory import build_pipeline, get_index
from .grounding import norm
from .memory import Conversation


def load_tests(path, split):
    cases = [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    return cases if split == "all" else [
        case for case in cases if case["split"] == split
    ]


def score_turn(res, expect):
    """Check behaviour, required facts and forbidden text."""
    text = norm(res.text)

    ok = res.behavior == expect["behavior"]
    ok = ok and all(
        norm(item) in text
        for item in expect.get("include", [])
    )
    ok = ok and not any(
        norm(item) in text
        for item in expect.get("exclude", [])
    )

    return ok


def run_cases(pipe, cases):
    results = []

    for case in cases:
        conv = Conversation(case["id"])

        for i, turn in enumerate(case["turns"]):
            res = pipe.turn(conv, turn["user"])

            results.append({
                "case": case["id"],
                "turn": i,
                "correct": score_turn(res, turn["expect"]),
                "behavior": res.behavior,
                "tier": res.tier,
                "cache_hit": res.cache_hit,
                "cost_usd": res.cost_usd,
                "latency_s": res.latency_s,
                "text": res.text
            })

    return results


def metrics(ledger, results, ingest_total):
    a = config.load("assumptions")

    n_turns = len(results)

    if not n_turns:
        raise ValueError("Cannot calculate metrics without results.")

    convs = {}

    for result in results:
        convs.setdefault(result["case"], []).append(
            result["correct"]
        )

    n_conv = len(convs)
    n_correct = sum(all(values) for values in convs.values())

    direct = ledger.total()

    ingest_share = (
        ingest_total /
        config.require(
            a["ingest_amortize_convs"],
            "assumptions.yaml:ingest_amortize_convs"
        )
    )

    monthly_convs = (
        config.require(a["employees"], "assumptions.yaml:employees")
        * config.require(
            a["convs_per_employee_month"],
            "assumptions.yaml:convs_per_employee_month"
        )
    )

    infra_share = (
        config.require(
            a["monthly_infra_usd"],
            "assumptions.yaml:monthly_infra_usd"
        ) / monthly_convs
    )

    per_conv = direct / n_conv + ingest_share + infra_share

    stages = [row["stage"] for row in ledger.rows]
    llm_calls = stages.count("llm_generate")

    return {
        "n_conv": n_conv,
        "n_turns": n_turns,
        "turn_acc": sum(r["correct"] for r in results) / n_turns,
        "conv_acc": n_correct / n_conv,
        "cost_per_conv": per_conv,
        "cost_per_correct": (
            per_conv * n_conv / n_correct
            if n_correct else float("inf")
        ),
        "cache_hit_rate": (
            sum(r["cache_hit"] for r in results) / n_turns
        ),
        "escalation_rate": (
            stages.count("escalation_llm") / llm_calls
            if llm_calls else 0.0
        ),
        "latency_s": (
            sum(r["latency_s"] for r in results) / n_turns
        )
    }


def run_experiment(
    cfg,
    tests_path,
    split,
    repeats=1,
    outdir="runs",
    max_hosted_calls=None
):
    """Run one configuration several times and save its results."""

    Path(outdir).mkdir(parents=True, exist_ok=True)

    cases = load_tests(tests_path, split)

    if not cases:
        raise RuntimeError(
            f"No test cases for split '{split}'"
        )

    _, _, ingest_ledger = get_index()
    ingest_total = ingest_ledger.total()

    ingest_ledger.save(Path(outdir) / "ingest.csv")

    name = cfg if isinstance(cfg, str) else cfg.name
    rows = []

    for rep in range(repeats):
        pipe = build_pipeline(
            cfg,
            f"{name}-{split}-r{rep}",
            max_hosted_calls
        )

        results = run_cases(pipe, cases)

        pipe.L.save(
            Path(outdir) / f"{name}-{split}-r{rep}.csv"
        )

        (
            Path(outdir) / f"{name}-{split}-r{rep}.json"
        ).write_text(
            json.dumps(results, indent=1),
            encoding="utf-8"
        )

        rows.append(
            metrics(pipe.L, results, ingest_total)
        )

    return rows


def summarize(rows):
    """Calculate mean and standard deviation across repeats."""

    if not rows:
        raise ValueError("No experiment results to summarize.")

    output = {}

    for key in rows[0]:
        values = [row[key] for row in rows]

        output[key] = (
            st.mean(values),
            st.pstdev(values) if len(values) > 1 else 0.0
        )

    return output


def markdown_table(summaries):
    header = (
        "| config | turn acc | conv acc | cost/conv (USD) "
        "| cost/correct (USD) | cache hit | escalation | latency (s) |\n"
        "|---|---|---|---|---|---|---|---|\n"
    )

    lines = []

    for name, summary in summaries.items():

        def fmt(key, precision=3):
            mean, std = summary[key]
            return (
                f"{mean:.{precision}f} "
                f"± {std:.{precision}f}"
            )

        lines.append(
            f"| {name} | {fmt('turn_acc')} "
            f"| {fmt('conv_acc')} "
            f"| {fmt('cost_per_conv', 6)} "
            f"| {fmt('cost_per_correct', 6)} "
            f"| {fmt('cache_hit_rate')} "
            f"| {fmt('escalation_rate')} "
            f"| {fmt('latency_s', 2)} |"
        )

    return header + "\n".join(lines)
