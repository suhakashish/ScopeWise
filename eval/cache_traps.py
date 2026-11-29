"""Test cache-trap (different grade/tier) and paraphrase pairs through ALL in one process."""
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from galent.factory import build_pipeline  # noqa: E402
from galent.memory import Conversation  # noqa: E402
from galent.pipeline import Pipeline  # noqa: E402


def main():
    pipe = build_pipeline("ALL", "cache-traps")
    pairs = [
        ("seed", "I am Grade 3 in a Tier 1 city. How much can I claim for food per day?"),
        ("trap_diff_grade", "I am Grade 5 in a Tier 1 city. How much can I claim for food per day?"),
        ("paraphrase_g3", "How much can a Grade 3 employee claim for lunch per day in a Tier 1 city?"),
    ]
    for label, q in pairs:
        conv = Conversation(f"ct-{label}")
        conv.update_slots(q)
        qvec = pipe.emb.encode([Pipeline._query(q, conv)])[0]
        hit_item = pipe.cache.lookup(qvec, conv.signature(), pipe.version, pipe.cfg.cache_thr)
        sim = float(np.dot(pipe.cache.items[0]["vec"], qvec)) if pipe.cache.items else 0.0
        res = pipe.turn(conv, q)
        print(f"{label:16s} | hit={res.cache_hit!s:5s} | tier={res.tier:16s} | sim_to_seed={sim:.3f} | {res.text[:70]!r}")


if __name__ == "__main__":
    main()
