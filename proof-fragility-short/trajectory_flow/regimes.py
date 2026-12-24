"""When should we leave a failed trajectory alone?

Pseudocode
----------
Draw independent development and test graphs. List all 64 paths for each.
Give action 1 a fixed probability p at every branch. Sample the initial path.
For each initially failed problem:
    compute exact success by summing path probabilities on accepted leaves
    for each possible prefix length, recompute success and cost if frozen
    for each noisy feedback score and flow time, tilt the path probabilities
Choose time and prefix on development means. Report them on held-out failures.
The synthetic score uses hidden outcomes to model a critic of controlled accuracy.
It is a diagnostic, never an input to any real prover experiment.
"""

import argparse
import csv
import itertools
import json
from pathlib import Path

import numpy as np

DEPTH = 6
PATHS = np.array(list(itertools.product([0, 1], repeat=DEPTH)))
BIASES = [0.5, 0.65, 0.8, 0.9, 0.97]
TIMES = [0.0, 0.125, 0.25, 0.5, 1.0, 2.0, 4.0]
QUALITIES = [0.35, 0.5, 0.55, 0.65, 0.8, 0.95]
N_RETRIES = 4


def worlds(seed, n):
    rng = np.random.default_rng(seed)
    # Sample two distinct children per node in each of six consecutive layers.
    edges = rng.random((n, DEPTH, 6, 6)).argsort(-1)[..., :2]
    facts = rng.random((n, 6)).argsort(-1)[:, :2]
    nodes = np.zeros((n, len(PATHS)), int)
    for j in range(DEPTH):
        nodes = edges[np.arange(n)[:, None], j, nodes, PATHS[:, j]]
    success = (nodes[:, :, None] == facts[:, None, :]).any(-1)
    return success, rng.random((n, DEPTH)), rng.random(success.shape)


def condition(world, p):
    y, u, noise = world
    idx = (u < p).astype(int) @ (2 ** np.arange(DEPTH - 1, -1, -1))
    keep = ~y[np.arange(len(y)), idx]
    base = np.prod(np.where(PATHS, p, 1 - p), axis=1)
    assert np.isclose(base.sum(), 1)
    return y[keep], PATHS[idx[keep]], noise[keep], base


def solve(prob, k=N_RETRIES):
    return 1 - (1 - prob) ** k


def interval(a):
    # Normal approximation for paired graph differences; graph is the sampling unit.
    se = 1.96 * np.std(a, ddof=1) / np.sqrt(len(a))
    return [float(v * 100) for v in (a.mean(), a.mean() - se, a.mean() + se)]


def tilt(y, base, s):
    # Binary scores allow us to integrate the ODE exactly via two weighted groups.
    # For s=0,1, multiply the mass of group 1 by exp(time) before normalizing.
    start = (y * base).sum(1)
    mass = (s * base).sum(1)
    good = (s * y * base).sum(1)
    cov = good - start * mass
    z = np.expm1(np.array(TIMES))[:, None]
    one = (start + z * good) / (1 + z * mass)
    assert np.allclose(one[0], start)
    assert np.all((one[-1] - one[0]) * cov >= -1e-12)
    return solve(one), cov


def prefix(y, initial, base):
    same = np.ones_like(y, dtype=bool)
    fixed = []
    budget = []
    for j in range(DEPTH):
        if j:
            same &= initial[:, j - 1, None] == PATHS[:, j - 1]
        mass = base * same
        prob = (mass * y).sum(1) / mass.sum(1)
        fixed.append(solve(prob))
        budget.append(solve(prob, DEPTH * N_RETRIES // (DEPTH - j)))
    return np.array(fixed), np.array(budget)


def run(n, seed, out):
    train = worlds(seed, n)
    test = worlds(seed + 1, n)
    grid = []
    prefixes = []
    controls = []
    for p in BIASES:
        dev = condition(train, p)
        ev = condition(test, p)
        y, initial, _noise, base = ev
        restart = solve((y * base).sum(1))
        flat = solve(y.mean(1))
        control = {
            "p": p,
            "failures": len(y),
            "restart": restart.mean(),
            "uniform": flat.mean(),
            "uniform_gain_pp": interval(flat - restart),
            "initial_repeat_prob": np.prod(np.where(initial, p, 1 - p), 1).mean(),
        }
        for j, (d, e) in enumerate(
            zip(prefix(*[dev[i] for i in (0, 1, 3)]), prefix(y, initial, base))
        ):
            name = ["four_retries", "24_actions"][j]
            best = int(d.mean(1).argmax())
            control[name] = {"prefix": best, "gain_pp": interval(e[best] - restart)}
            for k, r in enumerate(e):
                prefixes.append(
                    {
                        "p": p,
                        "budget": name,
                        "kept": k,
                        "test_solve": r.mean(),
                        "dev_solve": d[k].mean(),
                        "gain_pp": 100 * (r - restart).mean(),
                    }
                )
        controls.append(control)
        for q in QUALITIES:

            def curve(data, q=q):
                labels, _, u, b = data
                scores = np.where(u < q, labels, ~labels)
                return tilt(labels, b, scores)

            dev_curve, _ = curve(dev)
            curve_test, cov = curve(ev)
            best = int(dev_curve.mean(1).argmax())
            for i, t in enumerate(TIMES):
                gain, lo, hi = interval(curve_test[i] - restart)
                grid.append(
                    {
                        "p": p,
                        "accuracy": q,
                        "time": t,
                        "selected": i == best,
                        "n": len(y),
                        "dev_solve": dev_curve[i].mean(),
                        "test_solve": curve_test[i].mean(),
                        "gain_pp": gain,
                        "lo": lo,
                        "hi": hi,
                        "initial_cov": cov.mean(),
                    }
                )
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in [("tilts", grid), ("prefixes", prefixes)]:
        with (out / (name + ".csv")).open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0])
            w.writeheader()
            w.writerows(rows)
    (out / "summary.json").write_text(
        json.dumps(
            {"n_per_split": n, "seeds": [seed, seed + 1], "controls": controls},
            indent=2,
        )
    )
    for r in controls:
        print(r)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path)
    p.add_argument("--n", type=int, default=10000)
    p.add_argument("--seed", type=int, default=4917)
    a = p.parse_args()
    run(a.n, a.seed, a.out)
