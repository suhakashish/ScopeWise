"""Summarize cost and latency by pipeline stage."""

import argparse
import csv
from collections import defaultdict


def analyze(path):
    stages = defaultdict(
        lambda: {
            "calls": 0,
            "cost_usd": 0.0,
            "seconds": 0.0
        }
    )

    with open(path, newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            stage = stages[row["stage"]]

            stage["calls"] += 1
            stage["cost_usd"] += float(row["cost_usd"])
            stage["seconds"] += float(row["seconds"])

    print("\nScopeWise Stage Breakdown")
    print("-" * 65)
    print(
        f"{'Stage':<25}{'Calls':>8}"
        f"{'Cost (USD)':>16}{'Time (s)':>14}"
    )
    print("-" * 65)

    for name, values in sorted(stages.items()):
        print(
            f"{name:<25}"
            f"{values['calls']:>8}"
            f"{values['cost_usd']:>16.6f}"
            f"{values['seconds']:>14.3f}"
        )


def main():
    parser = argparse.ArgumentParser(
        description="Analyze ScopeWise stage costs."
    )

    parser.add_argument(
        "ledgers",
        nargs="+",
        help="Path(s) to ScopeWise ledger CSV file(s)."
    )

    args = parser.parse_args()
    for path in args.ledgers:
        analyze(path)


if __name__ == "__main__":
    main()