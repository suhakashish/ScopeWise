"""Probe raw Ollama /api/chat JSON keys and verify prompt_eval_count and eval_count > 0."""
import json
import os
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from galent import config  # noqa: E402


def main():
    models = config.load("models")["tiers"]
    host = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
    for tier in ("small", "large"):
        tag = config.require(models[tier]["id"], f"models.yaml:tiers.{tier}.id")
        payload = {
            "model": tag,
            "messages": [{"role": "user", "content": "Say hello in five words."}],
            "stream": False,
            "options": {"temperature": 0, "num_predict": 32},
        }
        req = urllib.request.Request(
            f"{host}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=180) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        print(
            f"[{tier}:{tag}] keys={sorted(raw.keys())} "
            f"prompt_eval_count={raw.get('prompt_eval_count')} eval_count={raw.get('eval_count')}"
        )


if __name__ == "__main__":
    main()
