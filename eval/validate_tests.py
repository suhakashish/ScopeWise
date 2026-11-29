"""Validate data/tests.jsonl schema, behaviors, split counts, disjoint topics, and fact-sheet alignment."""
import json
import re
import sys
from collections import Counter
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
fs = yaml.safe_load((ROOT / "data" / "fact_sheet.yaml").read_text(encoding="utf-8"))
fact_vals = {str(f["value"]) for f in fs["facts"]}
cases = [json.loads(l) for l in (ROOT / "data" / "tests.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]

valid_behaviors = {"answer", "clarify", "refuse", "handoff"}
splits = Counter(c["split"] for c in cases)
behaviors = Counter()
dev_topics, held_topics = set(), set()

for c in cases:
    assert c["split"] in {"dev", "heldout"}, f"Invalid split in {c['id']}"
    (dev_topics if c["split"] == "dev" else held_topics).add(c["topic"])
    for t in c["turns"]:
        b = t["expect"]["behavior"]
        assert b in valid_behaviors, f"Invalid behavior {b} in {c['id']}"
        behaviors[b] += 1
        for inc in t["expect"].get("include", []):
            if re.fullmatch(r"\d+(?:\.\d+)?", str(inc)):
                assert str(inc) in fact_vals, f"Numeric include {inc} in {c['id']} not in fact_sheet.yaml"

assert dev_topics.isdisjoint(held_topics), f"Topic overlap: {dev_topics & held_topics}"
print(f"validate_tests OK: {len(cases)} cases, splits={dict(splits)}, behaviors={dict(behaviors)}")
print(f"dev_topics={sorted(dev_topics)}")
print(f"heldout_topics={sorted(held_topics)}")
