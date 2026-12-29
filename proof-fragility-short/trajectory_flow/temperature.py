"""Hold first failures fixed and vary only the temperature of later Qwen retries."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from online import cases
from regimes import PATHS, interval, solve


def run(src, out):
    # Reconstruct the original nodes. For each failed graph and temperature:
    # multiply the six local action probabilities for every complete path,
    # sum the mass on successful paths, then allow four independent restarts.
    rows = json.loads((src / "rows.json").read_text())
    meta = json.loads((src / "qwen.json").read_text())
    logits = np.load(src / "qwen.npy")
    graphs = {(s, i): g for s, i, g in cases(meta["seeds"], meta["n"])}
    curves = []
    for temp in [1.0, 1.25, 1.5, 2.0, 3.0, 4.0, 8.0, 16.0, np.inf]:
        answers = []
        for r in rows:
            seed, i = r["seed"], r["graph"]
            edges, facts, _ = graphs[seed, i]
            v = logits[meta["seeds"].index(seed), i] / temp
            prob = np.exp(v - np.logaddexp.reduce(v, axis=-1, keepdims=True))
            nodes = np.zeros(len(PATHS), int)
            weight = np.ones(len(PATHS))
            for t, actions in enumerate(PATHS.T):
                weight *= prob[t, nodes, actions]
                nodes = np.asarray(edges[t])[nodes, actions]
            y = np.isin(nodes, list(facts))
            assert np.isclose(weight.sum(), 1)
            first = np.flatnonzero((PATHS == r["initial"]).all(1)).item()
            assert not y[first]
            for a in r["restart"]:
                assert y[np.flatnonzero((PATHS == a["path"]).all(1)).item()] == a["ok"]
            answers.append([weight[first], weight[y].sum()])
        repeats, p = np.asarray(answers).T
        if temp == 1:
            baseline = solve(p)
        curves.append(
            [
                "uniform" if np.isinf(temp) else temp,
                len(p),
                repeats.mean(),
                p.sum(),
                solve(p, 2).sum(),
                solve(p).sum(),
                *interval(solve(p) - baseline),
            ]
        )
    out.mkdir(parents=True, exist_ok=True)
    with (out / "temperature.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "temperature",
                "n",
                "initial_repeat_probability",
                "expected_1",
                "expected_2",
                "expected_4",
                "gain_pp",
                "lo",
                "hi",
            ]
        )
        w.writerows(curves)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    run(
        Path(__file__).resolve().parent / "results/online/qwen", parser.parse_args().out
    )
