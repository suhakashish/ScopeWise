"""Warm up both local Ollama tiers with one dummy call each (not logged to ledger)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from galent import config  # noqa: E402
from galent.ledger import Ledger  # noqa: E402
from galent.llm import llm  # noqa: E402


def main():
    # Dummy ledger in memory only; never saved or reported.
    config.override("assumptions", {
        "gpu_watts": 1, "cpu_watts": 1, "kwh_price_usd": 0, "hw_price_usd": 1,
        "hw_life_hours": 1, "utilization": 1, "employees": 1,
        "convs_per_employee_month": 1, "monthly_infra_usd": 0, "ingest_amortize_convs": 1,
    })
    try:
        for tier in ("small", "large"):
            res = llm(
                [{"role": "user", "content": "Reply with OK."}],
                tier,
                Ledger("warmup", "warmup"),
                system="Reply with OK.",
                stage="warmup",
            )
            print(f"warmed {tier} ({res.model}): in={res.prompt_tokens} out={res.completion_tokens} text={res.text[:40]!r}")
    finally:
        config.clear_overrides()


if __name__ == "__main__":
    main()
