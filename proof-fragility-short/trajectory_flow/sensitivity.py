"""Repeat with every failed start, weighting each theorem equally."""

import json
import sys
from math import comb
from pathlib import Path

import numpy as np
from workbook import fit, fold, load


def run(data, out):
    d = load(data)
    results = []
    for k in range(5):
        model, _ = fit(d, k)
        for pid, p in d.items():
            if fold(pid) != k:
                continue
            attempts = p["attempts"]
            starts = [i for i, a in enumerate(attempts) if not a["ok"]]
            if not starts:
                continue
            feats = np.stack([a["x"] for a in attempts])
            pred = model.predict(feats[starts], [p["c"]] * len(starts))
            result = {"pid": pid}
            for budget in [1, 2, 4]:
                scores = []
                for i, y in zip(starts, pred):
                    x = feats[i]
                    pool = [j for j in range(8) if j != i]
                    delta = feats[pool] - x
                    direction = np.sum(delta * (y - x), axis=(1, 2)) / (
                        np.linalg.norm(delta, axis=(1, 2)) + 1e-8
                    )
                    shortest = [-len(attempts[j]["code"]) for j in pool]

                    def success(values, attempts=attempts, pool=pool, budget=budget):
                        return int(
                            any(
                                attempts[pool[j]]["ok"]
                                for j in np.argsort(-np.asarray(values), kind="stable")[
                                    :budget
                                ]
                            )
                        )

                    scores.append(
                        [
                            1 - comb(len(starts) - 1, budget) / comb(7, budget),
                            success(shortest),
                            success(direction),
                        ]
                    )
                result[str(budget)] = np.mean(scores, axis=0).tolist()
            results.append(result)
    print(len(results), "theorems. Restart, shortest, direction")
    for b in [1, 2, 4]:
        print(b, np.sum([r[str(b)] for r in results], axis=0))
    (out / "sensitivity.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
