"""Sample GPU power draw via nvidia-smi during 60s of generation (prints only; never edits configs)."""
import argparse
import shutil
import statistics
import subprocess
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from galent import config  # noqa: E402
from galent.ledger import Ledger  # noqa: E402
from galent.llm import llm  # noqa: E402


def _sample_power(stop_event, samples):
    while not stop_event.is_set():
        res = subprocess.run(
            ["nvidia-smi", "--query-gpu=power.draw", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
        )
        if res.returncode == 0:
            for line in res.stdout.strip().splitlines():
                try:
                    samples.append(float(line.strip()))
                except ValueError:
                    pass
        time.sleep(1.0)


def main():
    parser = argparse.ArgumentParser(description="Measure GPU power draw during Ollama generation.")
    parser.add_argument("--tier", default="large", choices=["small", "large"])
    parser.add_argument("--seconds", type=int, default=60)
    args = parser.parse_args()

    if not shutil.which("nvidia-smi"):
        print("nvidia-smi not found on PATH (CPU-only host); cannot sample GPU power.")
        return

    limit = subprocess.run(
        ["nvidia-smi", "--query-gpu=power.limit", "--format=csv,noheader,nounits"],
        capture_output=True,
        text=True,
    )
    if limit.returncode == 0 and limit.stdout.strip():
        print(f"Rated GPU power limit (W): {limit.stdout.strip()}")

    config.override("assumptions", {
        "gpu_watts": 1, "cpu_watts": 1, "kwh_price_usd": 0, "hw_price_usd": 1,
        "hw_life_hours": 1, "utilization": 1, "employees": 1,
        "convs_per_employee_month": 1, "monthly_infra_usd": 0, "ingest_amortize_convs": 1,
    })
    samples = []
    stop_event = threading.Event()
    sampler = threading.Thread(target=_sample_power, args=(stop_event, samples), daemon=True)
    sampler.start()
    try:
        end = time.monotonic() + args.seconds
        while time.monotonic() < end:
            llm(
                [{"role": "user", "content": "Explain travel meal reimbursement limits in 80 words."}],
                args.tier,
                Ledger("power-probe", "power"),
                system="Be concise.",
                stage="power_probe",
            )
    finally:
        stop_event.set()
        sampler.join(timeout=2.0)
        config.clear_overrides()

    if samples:
        print(f"Samples={len(samples)} Mean={statistics.mean(samples):.2f}W Max={max(samples):.2f}W")
    else:
        print("No power samples recorded from nvidia-smi.")


if __name__ == "__main__":
    main()
