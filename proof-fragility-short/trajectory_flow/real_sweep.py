"""Workbook intervention strength curves. Selection is separate from test scoring."""

import argparse
import csv
from pathlib import Path

import numpy as np
from explore import ARMS, evaluate, fit
from regimes import TIMES, interval
from workbook import fold, load


def held_out_predictions(data, excluded=None):
    # Each validation value model excludes both its own fold and the outer test fold.
    def features(x):
        return np.r_[x.mean(0), x.std(0), x[0], x[-1]]

    groups = []
    for k in range(5):
        if k == excluded:
            continue
        train = [
            a
            for pid, g in data.items()
            if fold(pid) not in (k, excluded)
            for a in g["attempts"]
        ]
        weights = fit([features(a["x"]) for a in train], [a["ok"] for a in train])
        for pid, g in data.items():
            if fold(pid) != k or g["attempts"][0]["ok"]:
                continue
            x = np.stack([a["x"] for a in g["attempts"]])
            y = np.array([a["ok"] for a in g["attempts"]])
            groups.append(
                (
                    pid,
                    x.reshape(8, -1),
                    np.stack([features(a) for a in x]) @ weights,
                    y,
                    None,
                )
            )
    return groups


def sweep(data, out):
    groups = held_out_predictions(data)
    choices = []
    for f in range(5):
        inner = held_out_predictions(data, f)
        assert all(fold(r[0]) != f for r in inner)
        choices.append(
            np.stack([evaluate(inner, t)[:, :, :3].mean(0) for t in TIMES]).argmax(0)
        )
    # For each strength, enumerate all subsets of failed checks exactly.
    # The value ranker is already cross-fitted. The outer sweep below is exploratory.
    scores = np.stack([evaluate(groups, t)[:, :, :3] for t in TIMES])
    assert np.allclose(scores[0, :, 2:, :], scores[0, :, 0:1, :])
    folds = np.array([fold(r[0]) for r in groups])
    rows = []
    for a, arm in enumerate(ARMS):
        for k, b in enumerate([1, 2, 4]):
            baseline = scores[0, :, 0, k]
            for i, t in enumerate(TIMES):
                x = scores[i, :, a, k]
                rows.append([arm, b, t, x.sum(), *interval(x - baseline)])
            if a >= 2:
                # Select t on the other four folds, then evaluate on this fold.
                sel = np.zeros(len(groups))
                for f in range(5):
                    test = folds == f
                    idx = choices[f][a, k]
                    sel[test] = scores[idx, test, a, k]
                rows.append(
                    [arm, b, "fold-selected", sel.sum(), *interval(sel - baseline)]
                )
    out.mkdir(exist_ok=True, parents=True)
    with (out / "workbook.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["arm", "checks", "strength", "solves", "delta_pp", "lo", "hi"])
        w.writerows(rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("data", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    sweep(load(args.data), args.out)
