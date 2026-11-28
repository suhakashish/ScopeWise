"""Command-line runner for ScopeWise evaluation experiments."""

import argparse
from galent.receipt import create_receipt
from galent.evalkit import run_experiment, summarize, markdown_table
from galent.pipeline import CONFIGS


def main():
    parser = argparse.ArgumentParser(
        description="Run ScopeWise evaluation experiments."
    )

    parser.add_argument(
        "--config",
        choices=list(CONFIGS.keys()),
        default="B0"
    )

    parser.add_argument(
        "--split",
        choices=["dev", "heldout", "all"],
        default="dev"
    )

    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--tests", default="data/tests.jsonl")
    parser.add_argument("--outdir", default="runs")

    args = parser.parse_args()
    create_receipt(
        args.config,
        f"{args.outdir}/{args.config}-{args.split}-receipt.json"
    )
    rows = run_experiment(
        args.config,
        args.tests,
        args.split,
        repeats=args.repeats,
        outdir=args.outdir
    )

    summary = summarize(rows)

    print(f"\nScopeWise Evaluation: {args.config}")
    print(markdown_table({args.config: summary}))


if __name__ == "__main__":
    main()