"""Check consistency between data/fact_sheet.yaml and data/policies/*.md."""
import re
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
fs = yaml.safe_load((ROOT / "data" / "fact_sheet.yaml").read_text(encoding="utf-8"))
fact_vals = {str(f["value"]) for f in fs["facts"]}
# Structural allow-list (grades, city tiers, and policy table headers)
ALLOW = {"1", "2", "3", "4", "5"}

policy_text = "\n".join(
    p.read_text(encoding="utf-8")
    for p in sorted((ROOT / "data" / "policies").glob("*.md"))
)

missing_facts = [f["id"] for f in fs["facts"] if str(f["value"]) not in policy_text]
assert not missing_facts, f"Fact values missing from policies: {missing_facts}"

forbidden_found = [t for t in fs["not_covered"] if t.lower() in policy_text.lower()]
assert not forbidden_found, f"not_covered topics found in policies: {forbidden_found}"

nums = set(re.findall(r"\b\d+(?:\.\d+)?\b", policy_text))
unknown = sorted(nums - fact_vals - ALLOW)
assert not unknown, f"Numbers in policies not in fact_sheet or allow-list: {unknown}"

print(f"check_facts OK: {len(fs['facts'])} facts verified, allow-list={sorted(ALLOW)}, unknown={unknown}")
