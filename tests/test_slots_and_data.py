import json
import re
from pathlib import Path
import yaml

from galent.memory import Conversation

ROOT = Path(__file__).resolve().parents[1]


def test_update_slots_formats_and_category_order():
    for msg, expected in [
        ("Grade 3", "3"),
        ("G3", "3"),
        ("grade-4", "4"),
    ]:
        c = Conversation("t")
        c.update_slots(msg)
        assert c.slots["grade"] == expected

    for msg, expected in [
        ("Tier 2", "2"),
        ("tier: 1", "1"),
    ]:
        c = Conversation("t")
        c.update_slots(msg)
        assert c.slots["city_tier"] == expected

    # First-match-wins: client_entertainment precedes meals even though both match "dinner".
    c = Conversation("t")
    c.update_slots("What is the limit for a client dinner?")
    assert c.category == "client_entertainment"


def test_fact_sheet_policies_and_tests_consistency():
    fs = yaml.safe_load((ROOT / "data" / "fact_sheet.yaml").read_text(encoding="utf-8"))
    policy_text = "\n".join(
        p.read_text(encoding="utf-8")
        for p in sorted((ROOT / "data" / "policies").glob("*.md"))
    )
    low_policy = policy_text.lower()

    # Every fact value must appear in at least one policy file.
    for fact in fs["facts"]:
        assert str(fact["value"]) in policy_text, f"Missing fact {fact['id']}={fact['value']} in policies"

    # No not_covered topic may appear in any policy file.
    for topic in fs["not_covered"]:
        assert topic.lower() not in low_policy, f"Forbidden not_covered topic {topic!r} found in policies"

    # Dev and heldout topics in data/tests.jsonl must be disjoint.
    cases = [
        json.loads(line)
        for line in (ROOT / "data" / "tests.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    dev_topics = {c["topic"] for c in cases if c["split"] == "dev"}
    heldout_topics = {c["topic"] for c in cases if c["split"] == "heldout"}
    assert dev_topics.isdisjoint(heldout_topics)

    # Every numeric include in tests.jsonl must be a value in fact_sheet.yaml.
    fact_vals = {str(f["value"]) for f in fs["facts"]}
    for c in cases:
        for t in c["turns"]:
            for inc in t["expect"].get("include", []):
                if re.fullmatch(r"\d+(?:\.\d+)?", str(inc)):
                    assert str(inc) in fact_vals, f"Numeric include {inc} not in fact_sheet.yaml"
