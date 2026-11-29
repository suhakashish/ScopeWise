"""List failed turns from a dev results JSON file (refuses heldout files)."""
import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
if "heldout" in path.name.lower():
    sys.exit("Refusing to inspect heldout failures.")

tests = {c["id"]: c for c in (json.loads(l) for l in Path("data/tests.jsonl").read_text(encoding="utf-8").splitlines() if l.strip())}
rows = json.loads(path.read_text(encoding="utf-8"))
fails = [r for r in rows if not r["correct"]]
print(f"{len(fails)}/{len(rows)} failed turns in {path.name}:")
for r in fails:
    exp = tests[r["case"]]["turns"][r["turn"]]["expect"]
    print(f"  {r['case']} t{r['turn']}: exp={exp} got={r['behavior']}/{r['tier']} | {r['text'][:180]!r}")
