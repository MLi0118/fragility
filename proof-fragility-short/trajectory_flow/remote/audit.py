"""Audit every accepted (theorem, proof) in a new Lean process after generation."""

import argparse
import json
import sys
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("team", type=Path)
p.add_argument("folder", type=Path)
a = p.parse_args()
sys.path.append(str(a.team.resolve()))
from verifier import Pool

data = {}
for path in Path("data").glob("ds_harvest*.json"):
    data.update(json.loads(path.read_text()))
rows = [json.loads(r) for r in (a.folder / "rows.jsonl").read_text().splitlines()]
assert all(0 < r["cost"] == len(r["ids"]) for r in rows)
successes = {(r["pid"], r["body"]) for r in rows if r["status"] == "pass"}
with Pool(1) as pool:
    for pid, body in sorted(successes):
        if not pool.check(data[pid]["stmt"], body, timeout=90)["ok"]:
            raise RuntimeError(f"Failed recheck of {pid}")
result = {
    "completed": len(rows),
    "accepted": sum(r["status"] == "pass" for r in rows),
    "distinct_verified": len(successes),
}
(a.folder / "audit.json").write_text(json.dumps(result, indent=2))
print(result)
