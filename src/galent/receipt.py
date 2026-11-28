"""Generate a reproducibility receipt for ScopeWise experiments."""

import hashlib
import json
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from . import config


def file_hash(path):
    path = Path(path)

    if not path.exists():
        return None

    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_commit():
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True
        ).strip()
    except (subprocess.SubprocessError, FileNotFoundError):
        return None


def create_receipt(config_name, output_path="runs/receipt.json"):
    receipt = {
        "project": "ScopeWise",
        "config": config_name,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "git_commit": git_commit(),
        "models_config_sha256": file_hash("configs/models.yaml"),
        "assumptions_sha256": file_hash("configs/assumptions.yaml"),
        "slots_sha256": file_hash("configs/slots.yaml"),
    }

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    output.write_text(
        json.dumps(receipt, indent=2),
        encoding="utf-8"
    )

    return receipt