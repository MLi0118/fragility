"""Cross-fitted replay. No generation or verifier calls."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from flow import Transport


def lines(code):
    return [s for s in code.partition(":= by")[2].splitlines() if s.strip()]


def encode(body):
    rows = []
    for s in body or [""]:
        t = s.strip().split(" ")[0]
        rows.append(
            [
                min(len(s) / 80, 2),
                min((len(s) - len(s.lstrip())) / 8, 2),
                min(len(body) / 20, 3),
                float(":= by" in s),
                float("[" in s),
                float(" at " in s),
                float("⟨" in s),
                float("^" in s),
                *[
                    float(t.startswith(w))
                    for w in (
                        "have",
                        "rw",
                        "simp",
                        "linarith",
                        "nlinarith",
                        "exact",
                        "apply",
                        "ring",
                        "norm",
                        "intro",
                        "calc",
                        "·",
                    )
                ],
            ]
        )
    return np.array(
        [
            np.interp(np.linspace(0, 1, 10), np.linspace(0, 1, len(rows)), r)
            for r in np.array(rows).T
        ]
    ).T


def context(stmt):
    s = stmt.rsplit("theorem", 1)[-1]
    return [min(len(s) / 300, 3)] + [
        float(w in s)
        for w in ("ℝ", "ℕ", "ℤ", "∀", "∃", "^", "≤", "≥", "∑", "∣", "∧", "/", "Finset")
    ]


def fold(pid):
    return int(hashlib.sha256(pid.encode()).hexdigest(), 16) % 5


def load(data):
    d = {}
    for f in ("ds_harvest.json", "ds_harvest2.json"):
        batch = json.loads((data / f).read_text())
        assert not d.keys() & batch.keys()
        d.update(batch)
    for p in d.values():
        p["c"] = context(p["stmt"])
        for a in p["attempts"]:
            assert a["code"].startswith(p["stmt"])
            a["x"] = encode(lines(a["code"]))
    return d


def fit(d, k):
    pairs = []
    for pid, p in d.items():
        if fold(pid) == k:
            continue
        for a in p["attempts"]:
            if not a["ok"]:
                for b in p["attempts"]:
                    if b["ok"]:
                        pairs.append((a["x"], b["x"], p["c"]))
    return Transport(*zip(*pairs)), len(pairs)


def point(x, y, n):
    # Approximate peak displacement on a dense, continuous progress grid.
    grid = np.linspace(0, 1, 501)
    e = np.mean((x - y) ** 2, axis=1)
    smooth = np.exp(-0.5 * ((grid[:, None] - np.linspace(0, 1, len(e))) / 0.10) ** 2)
    t = grid[np.argmax((smooth @ e) / smooth.sum(1))]
    return round(t * max(n - 1, 0))


def summary(rows):
    rng = np.random.default_rng(52)
    indices = rng.integers(len(rows), size=(10000, len(rows)))
    result = {}
    for k in [1, 2, 4, 7]:
        base = np.array([r["restart"][str(k)] for r in rows])
        result[k] = {}
        for name in [
            "restart",
            "first",
            "shortest",
            "closest",
            "flow",
            "one_step",
            "direction",
            "linear",
        ]:
            a = np.array([r[name][str(k)] for r in rows])
            ci = np.quantile((a - base)[indices].mean(1), [0.025, 0.975])
            result[k][name] = [
                round(float(a.sum()), 3),
                *[round(float(v) * 100, 2) for v in ci],
            ]
    return result


def run(data, out):
    d = load(data)
    labels = json.loads((data / "ds_labels_final.json").read_text())
    rows = []
    cuts = []
    counts = []
    for k in range(5):
        model, count = fit(d, k)
        counts.append(count)

        # Exploratory controls added after the first replay.
        def features(x):
            return np.r_[1.0, x.mean(0), x.std(0), x[0], x[-1]]

        train = [a for pid, p in d.items() if fold(pid) != k for a in p["attempts"]]
        X = np.stack([features(a["x"]) for a in train])
        w = np.linalg.solve(
            X.T @ X + 5 * np.eye(X.shape[1]), X.T @ np.array([a["ok"] for a in train])
        )
        for pid, p in d.items():
            if fold(pid) != k or p["attempts"][0]["ok"]:
                continue
            a, *pool = p["attempts"]
            assert len(pool) == 7
            x = a["x"]
            y = model.predict([x], [p["c"]])[0]
            z = model.predict([x], [p["c"]], steps=1)[0]
            r = {"pid": pid, "fold": k, "cut": point(x, y, len(lines(a["code"])))}
            for name, v in [
                ("first", None),
                ("shortest", None),
                ("closest", x),
                ("flow", y),
                ("one_step", z),
                ("direction", y),
                ("linear", None),
            ]:
                scores = [
                    i
                    if name in ("first", "linear")
                    else len(b["code"])
                    if name == "shortest"
                    else np.mean((b["x"] - v) ** 2)
                    for i, b in enumerate(pool)
                ]
                if name == "direction":
                    scores = [
                        -np.sum((b["x"] - x) * (y - x))
                        / (np.linalg.norm(b["x"] - x) + 1e-8)
                        for b in pool
                    ]
                if name == "linear":
                    scores = [-features(b["x"]) @ w for b in pool]
                order = np.argsort(scores, kind="stable")
                r[name] = {
                    str(j): int(any(pool[i]["ok"] for i in order[:j]))
                    for j in (1, 2, 4, 7)
                }
            from math import comb

            bad = sum(not b["ok"] for b in pool)
            r["restart"] = {str(j): 1 - comb(bad, j) / comb(7, j) for j in (1, 2, 4, 7)}
            rows.append(r)
        for a in labels:
            if fold(a["pid"]) != k:
                continue
            s = a["code"]
            body = lines(s)
            n = len(body)
            assert n == a["n_lines"]
            x = encode(body)
            y = model.predict([x], [context(s.partition(":= by")[0])])[0]
            cuts.append(
                {
                    "pid": a["pid"],
                    "n": n,
                    "truth": a["i_star"],
                    "flow": point(x, y, n),
                    "middle": n // 2,
                    "last": n - 1,
                    "first": 0,
                }
            )
    report = {
        "theorems": len(d),
        "first_failed": len(rows),
        "training_pairs": counts,
        "verification_budget": summary(rows),
        "labels": len(cuts),
        "cut_hits": {
            m: sum(r[m] == r["truth"] for r in cuts)
            for m in ["flow", "middle", "first", "last"]
        },
        "random_expected": sum(1 / r["n"] for r in cuts),
    }
    for file, value in [("replay", rows), ("cuts", cuts), ("summary", report)]:
        (out / (file + ".json")).write_text(json.dumps(value, indent=2))
    print(json.dumps(report))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("data", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    a.out.mkdir(exist_ok=True, parents=True)
    run(a.data, a.out)
