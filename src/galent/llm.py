"""Local Ollama LLM client with cost and latency tracking."""

from dataclasses import dataclass
import json
import urllib.request
import urllib.error

from . import config


@dataclass
class LLMResult:
    text: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    model: str = ""


def llm(messages, tier, ledger, system=None, stage="llm_generate"):
    models = config.load("models")
    model_cfg = models["tiers"][tier]

    model = config.require(
        model_cfg["id"],
        f"models.yaml:tiers.{tier}.id"
    )

    host = config.require(
        model_cfg.get("host", "http://localhost:11434"),
        "models.yaml:Ollama host"
    )

    prompt_messages = []

    if system:
        prompt_messages.append({
            "role": "system",
            "content": system
        })

    prompt_messages.extend(messages)

    payload = {
        "model": model,
        "messages": prompt_messages,
        "stream": False,
        "options": {
            "temperature": 0,
            "num_predict": model_cfg.get("max_tokens", 400)
        }
    }

    request = urllib.request.Request(
        f"{host.rstrip('/')}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with ledger.timed(stage, watts_key="gpu_watts") as box:
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                result = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            raise RuntimeError(
                f"Could not connect to Ollama at {host}. "
                "Check that Ollama is running."
            ) from exc

        message = result.get("message", {})

        box["model"] = model
        box["backend"] = "ollama"
        box["in_tokens"] = result.get("prompt_eval_count", 0)
        box["out_tokens"] = result.get("eval_count", 0)

    return LLMResult(
        text=message.get("content", ""),
        prompt_tokens=result.get("prompt_eval_count", 0),
        completion_tokens=result.get("eval_count", 0),
        model=model
    )