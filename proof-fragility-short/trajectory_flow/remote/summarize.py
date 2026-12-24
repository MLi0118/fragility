"""Report solve counts only for complete paired cohorts, never score missing trials as failures."""

import argparse
import json
from collections import Counter
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("folder", type=Path)
folder = p.parse_args().folder
cfg = json.loads((folder / "config.json").read_text())
log = folder / "rows.jsonl"
trials = {}
for line in log.read_text().splitlines():
    r = json.loads(line)
    key = r["pid"], r["arm"], r["round"]
    assert key not in trials
    trials[key] = r
print("Recorded trials", len(trials), Counter(t["status"] for t in trials.values()))
for budget in range(1, cfg["rounds"] + 1):
    complete = []
    for pid in cfg["jobs"]:
        costs = {}
        for a in cfg["arms"]:
            total = 0
            for k in range(budget):
                row = trials.get((pid, a, k))
                if not row:
                    break
                total += row["cost"]
                if row["status"] == "pass" or k + 1 == budget:
                    costs[a] = (row["status"] == "pass", total)
                    break
        if len(costs) == len(cfg["arms"]):
            complete.append(costs)
    print("Round", budget, "paired problems", len(complete), "of", len(cfg["jobs"]))
    if len(complete) != len(cfg["jobs"]):
        continue
    for a in cfg["arms"]:
        n = sum(c[a][0] for c in complete)
        total = sum(c[a][1] for c in complete)
        print(
            a,
            n,
            "solves",
            total,
            "tokens",
            round(total / n, 2) if n else None,
            "tokens per solve",
        )
