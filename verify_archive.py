"""Offline integrity and headline checks. No model, network, or Lean process required."""
from collections import Counter
from pathlib import Path
import csv
import hashlib
import json
import re

BASE = Path(__file__).resolve().parent
LAB = BASE / "lean-experiments"
RUNS = LAB / "runs"


def ensure(value, context):
    if not value:
        raise ValueError(context)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def manifests():
    count = 0
    for stage in ("phase3a", "phase3b", "phase3c", "phase4"):
        folder = RUNS / stage
        manifest = read(folder / "artifacts.json")
        paths = manifest.get("hashes", manifest)
        root = folder if stage in ("phase3a", "phase3b") else LAB
        for name, expected in paths.items():
            data = (root / name).read_bytes()
            if stage == "phase3a" and name in ("comparison.csv", "prefixes.csv"):
                data = data.replace(b"\r\n", b"\n")
            if stage == "phase3c" and name == "README.md":
                # The next phase appended instructions to the original snapshot.
                data = data.split(b"## Phase 4\n")[0].rstrip() + b"\n"
            ensure(digest(data) == expected, (stage, name))
            count += 1
    for stage in ("diversity_diag", "aware", "transfer_lab"):
        root = RUNS / stage
        for line in (root / "SHA256SUMS").read_text().splitlines():
            expected, name = line.split(maxsplit=1)
            ensure(digest((root / name).read_bytes()) == expected, (stage, name))
            count += 1
    print(f"Matched {count} manifest entries")


def discovery():
    root = RUNS / "discovery"
    counts = Counter()
    seen = set()

    def check(s, b):
        key = digest((s + "\n" + b).encode())
        result = read(root / "checks" / (key + ".json"))
        ensure((s, b) == (result["s"], result["b"]), key)
        seen.add(key)
        return result["ok"]

    for row in read(root / "plan.json"):
        for tactic in ("norm_num", "ring", "omega", "positivity", "simp_all",
                       "linarith", "nlinarith", "field_simp <;> ring"):
            check(row["s"], "  " + tactic)
        if row["group"] == "claim":
            tags = tuple(sorted(set(s["tag"] for s in row["sources"])))
            outcomes = [check(row["s"], s["body"]) for s in row["sources"]]
            counts[tags, any(outcomes)] += 1
    ensure(len(seen) == 14600 and sum(counts.values()) == 1013, counts)
    ensure(counts[("failed",), True] == 103 and counts[("failed",), False] == 248, counts)
    print("Matched 14,600 discovery checks and 103/351 isolated claim successes")


def transfer():
    root = RUNS / "transfer_lab"
    wins = Counter()
    clean = set()
    for file in ("detail", "replication"):
        with (root / (file + ".csv")).open(newline="") as f:
            rows = list(csv.DictReader(f))
        if file == "detail":
            clean = {r["pid"] for r in rows if r["clean"] == "True"}
        for r in rows:
            if r["pid"] in clean and r["method"] in ("dsos", "strict", "geometry", "union"):
                wins[r["method"]] += int(r["ok"])
    ensure(len(clean) == 231 and wins == dict(dsos=107, strict=129, geometry=135, union=139), wins)
    print("Recounted transfer results on 231 distinct targets")


def restart_studies():
    count = 0
    for directory in (RUNS / "validation_pilot", RUNS / "readiness"):
        for manifest in sorted(directory.rglob("SHA256SUMS")):
            root = manifest.parent
            if root == RUNS / "readiness" / "findings":
                root = root.parent
            for line in manifest.read_text().splitlines():
                expected, name = line.split(maxsplit=1)
                path = root / name
                ensure(digest(path.read_bytes()) == expected, path)
                count += 1
    study = RUNS / "readiness" / "isolated"
    draws = 0
    for tag in ("dm", "dw", "gm", "gw", "sd"):
        result = read(study / f"{tag}-results.json")
        with (study / f"{tag}-results.csv").open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        ensure(len(rows) == result["n"], tag)
        draws += len(rows)
        for key in (("8", "16") if tag == "sd" else ("mid", "wide")):
            column = "p" + key if tag == "sd" else key + "_price"
            points = sum(int(row[column]) for row in rows)
            ensure(points == result[key]["points"], (tag, key))
            ensure((points <= result[key]["cut"]) == result[key]["passed"], (tag, key))
    ensure(draws == 13920, draws)
    print(f"Matched {count:,} restart manifest entries and recounted {draws:,} draws")


def main():
    for target in re.findall(r'\]\(([^)]+)\)', (BASE / "README.md").read_text()):
        if not target.startswith(("https:", "#")):
            ensure((BASE / target.split("#")[0]).exists(), target)
    manifests()
    restart_studies()
    discovery()
    transfer()


if __name__ == "__main__":
    main()
