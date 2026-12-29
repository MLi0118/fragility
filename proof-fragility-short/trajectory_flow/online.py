"""Fresh online generation on independent implication graphs, with optional Qwen logits."""

import argparse
import json
from pathlib import Path

import numpy as np

from generation import ARMS, draw, repetition, steer, summarize
from lean_test import D, graph, lean, verify, walk


def features(g, t, node, a):
    # Exclude terminal membership and sibling contrast at the last step.
    return np.r_[a, g[2][t, node, a, 1:] if t < D - 1 else [0.0, 0.0], 1.0]


def fit(seed):
    rng = np.random.default_rng(seed)
    xs = []
    ys = []
    for _ in range(180):
        g = graph(rng)
        for _ in range(10):
            path, _, ok = walk(g, rng)
            node = 0
            for t, a in enumerate(path):
                xs.append(features(g, t, node, a))
                ys.append(ok)
                node = g[0][t][node][a]
    x = np.asarray(xs)
    return np.linalg.solve(x.T @ x + 5 * np.eye(x.shape[1]), x.T @ np.asarray(ys))


def cases(seeds, n):
    for seed in seeds:
        rng = np.random.default_rng(seed)
        for i in range(n):
            yield seed, i, graph(rng)


def run(args):
    logits = np.load(args.logits) if args.logits else None
    if logits is not None:
        assert logits.shape == (len(args.seeds), args.n, D, 6, 2)
        assert np.isfinite(logits).all()
        assert (
            json.loads(args.logits.with_suffix(".json").read_text())["seeds"]
            == args.seeds
        )
    weights = {s: fit(s + 10000) for s in args.seeds}
    arms = ARMS + ("temp2", "uniform", "unique")
    rows = []
    tasks = {}
    initial_ok = 0
    for seed, i, g in cases(args.seeds, args.n):
        base = (
            logits[args.seeds.index(seed), i]
            if logits is not None
            else np.zeros((D, 6, 2))
        )
        w = weights[seed]
        uniforms = np.random.default_rng([seed, i, 938]).random((5, D))

        def sample(
            arm, k, history, g=g, base=base, w=w, uniforms=uniforms, seed=seed, i=i
        ):
            path = []
            node = 0
            for t in range(D):
                penalty = repetition(path, history, 2, hard=arm == "diversity")
                value = np.array([features(g, t, node, a) @ w for a in range(2)])
                # Convert the bounded value estimates to log odds.
                v = value.clip(0.05, 0.95)
                if arm == "temp2":
                    logits_step = base[t, node] / 2.0
                elif arm == "uniform":
                    logits_step = np.zeros(2)
                elif arm == "unique":
                    # Sample from base conditioned on not repeating a complete path.
                    # For each next action subtract the probability of forbidden suffixes.
                    logits_step = base[t, node].copy()
                    for a in [0, 1]:
                        excluded = 0.0
                        for previous in history:
                            if previous[: t + 1] != path + [a]:
                                continue
                            pos = g[0][t][node][a]
                            prob = 1.0
                            for j in range(t + 1, D):
                                b = previous[j]
                                lp = base[j, pos]
                                prob *= np.exp(lp[b] - np.logaddexp.reduce(lp))
                                pos = g[0][j][pos][b]
                            excluded += prob
                        logits_step[a] += (
                            np.log1p(-excluded) if excluded < 1.0 - 1e-14 else -np.inf
                        )
                    assert np.isfinite(logits_step).any()
                else:
                    logits_step = steer(
                        base[t, node], penalty, np.log(v / (1 - v)), arm, args.strength
                    )
                action = draw(logits_step, uniforms[k, t])
                path.append(action)
                node = g[0][t][node][action]
            ok = node in g[1]
            key = seed, i, tuple(path)
            if key not in tasks:
                tasks[key] = (lean(g, path), ok)
            return {"path": path, "ok": ok, "cost": D}

        first = sample("restart", 0, [])
        if first["ok"]:
            initial_ok += 1
            continue
        row = {"seed": seed, "graph": i, "initial": first["path"]}
        for arm in arms:
            h = [first["path"]]
            row[arm] = []
            for k in range(1, 5):
                trial = sample(arm, k, h)
                if arm == "unique":
                    assert trial["path"] not in h
                row[arm].append(trial)
                if trial["ok"]:
                    break
                h.append(trial["path"])
        rows.append(row)
    print("Verifying", len(tasks), "unique scripts", flush=True)
    verify(list(tasks.values()), args.scratch, args.toolchain)
    result = summarize(rows, arms)
    result.update(
        checked=len(tasks),
        initial_ok=initial_ok,
        seeds=args.seeds,
        n_per_seed=args.n,
        strength=args.strength,
        base="qwen" if args.logits else "uniform",
    )
    args.out.mkdir(exist_ok=True, parents=True)
    for name, obj in [("summary", result), ("rows", rows)]:
        (args.out / (name + ".json")).write_text(
            json.dumps(obj, indent=2 if name == "summary" else None)
        )
    print(result)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("scratch", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--logits", type=Path)
    p.add_argument("--seeds", type=int, nargs="+", default=[101, 211, 307])
    p.add_argument("--n", type=int, default=120)
    p.add_argument("--strength", type=float, default=1.0)
    p.add_argument("--toolchain", default="leanprover/lean4:v4.36.0-rc1")
    run(p.parse_args())
