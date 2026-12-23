"""Five paired search policies. Exact marginalization over failed subsets."""

import argparse
import itertools
import json
from pathlib import Path

import numpy as np
from history import original
from lean_test import graph, lean, verify, walk
from workbook import fold, load

ARMS = ["independent", "maxmin", "repulsive", "value", "both"]
SEEDS = [13, 31, 71]


def synthetic(folder):
    groups = []
    tasks = {}
    for seed in SEEDS:
        rng = np.random.default_rng(seed + 8031)
        train = np.random.default_rng(seed)

        def features(x):
            # Remove final action's score and sibling contrast, which disclose success.
            return np.r_[x[:, 0], x[-2, 1:]]

        X = []
        Y = []
        for _ in range(180):
            g = graph(train)
            for _ in range(10):
                _, x, y = walk(g, train)
                X.append(features(x))
                Y.append(y)
        w = fit(X, Y)
        for i, g, path, x, first in original(seed):
            trials = [(path, x, False), first] + [walk(g, rng) for _ in range(6)]
            a = np.stack([features(t[1]) for t in trials])
            outcomes = []
            for steps, _, ok in trials:
                key = (seed, i, tuple(steps))
                if key not in tasks:
                    tasks[key] = (lean(g, steps), ok)
                assert tasks[key][1] == ok
                outcomes.append(ok)
            groups.append(
                (f"{seed}/{i}", a, a @ w, np.asarray(outcomes), [t[0] for t in trials])
            )
    print("Checking", len(tasks), "scripts", flush=True)
    verify(list(tasks.values()), folder, "leanprover/lean4:v4.36.0-rc1")
    print("Lean verified", len(tasks), flush=True)
    return groups


def fit(X, Y):
    x = np.asarray(X, dtype=float)
    y = np.asarray(Y, dtype=float)
    return np.linalg.solve(x.T @ x + 5 * np.eye(x.shape[1]), x.T @ (y - y.mean()))


def workbook(folder):
    data = load(folder)

    def features(x):
        return np.r_[x.mean(0), x.std(0), x[0], x[-1]]

    groups = []
    for k in range(5):
        train = [a for pid, p in data.items() if fold(pid) != k for a in p["attempts"]]
        w = fit([features(a["x"]) for a in train], [a["ok"] for a in train])
        for pid, p in data.items():
            if fold(pid) != k:
                continue
            x = np.stack([a["x"] for a in p["attempts"]])
            y = np.array([a["ok"] for a in p["attempts"]])
            groups.append(
                (pid, x.reshape(8, -1), np.stack([features(a) for a in x]) @ w, y, None)
            )
    return groups


def policies(dist, v, history, pool, strength):
    d = dist[:, pool[:, :, None], history[:, None, :]]
    novelty = d.min(-1)
    # Gaussian repulsion averaged over previously failed candidates.
    repel = -np.exp(-0.5 * d**2).mean(-1)
    val = v[:, pool]

    def standard(a):
        return (a - a.mean(-1, keepdims=True)) / a.std(-1, keepdims=True).clip(1e-8)

    r = standard(repel)
    a = standard(val)
    # q_i' = q_i * (s_i - sum_j q_j s_j), uniform q(0).
    # Solve exactly at time 1. Equal total coefficient in the combined policy.
    scores = strength * np.stack(
        [np.zeros_like(a), np.zeros_like(a), r, a, (r + a) / 2], axis=1
    )
    weights = np.exp(scores - scores.max(-1, keepdims=True))
    # Ties follow original candidate order to reproduce the earlier max-min test.
    weights[:, 1] = np.eye(pool.shape[1])[novelty.argmax(-1)]
    return weights / weights.sum(-1, keepdims=True), novelty


def coordinates(dist):
    # Exact Euclidean embedding of the eight points in at most eight dimensions.
    d2 = dist**2
    gram = (d2[:, :1, :] + d2[:, :, :1] - d2) / 2
    eig, U = np.linalg.eigh(gram)
    return U * np.sqrt(eig.clip(0))[:, None, :]


def particles(coords, v, h, pool, p):
    # Evolve a uniform cloud of candidate features. Kernel regression smoothly
    # interpolates held-out value predictions. No verification outcomes enter here.
    x = coords[:, pool]
    fail = coords[:, h]
    values = v[:, pool]
    values = (values - values.mean(-1, keepdims=True)) / values.std(
        -1, keepdims=True
    ).clip(1e-8)

    def kernel(z, points):
        delta = z[:, :, :, None, :] - points[:, :, None, :, :]
        return np.exp(-np.sum(delta**2, -1) / 2), delta

    for arm in [2, 3, 4]:
        z = x.copy()
        for _ in range(12):
            velocity = 0.0
            if arm != 3:
                w, d = kernel(z, fail)
                velocity = velocity + (w[..., None] * d).mean(-2)
            if arm != 2:
                w, d = kernel(z, x)
                w = w / w.sum(-1, keepdims=True).clip(1e-12)
                centered = values[:, :, None, :] - np.sum(
                    w * values[:, :, None, :], -1, keepdims=True
                )
                velocity = velocity - ((w * centered)[..., None] * d).sum(-2)
            z += velocity * (2 / 12 if arm != 4 else 1 / 12)
        j = kernel(z, x)[0].argmax(-1)
        p[:, arm] = np.eye(x.shape[2])[j].mean(-2)
    return p


def evaluate(groups, strength=1.0, transport=False):
    x = np.stack([g[1] for g in groups])
    v = np.stack([g[2] for g in groups])
    y = np.stack([g[3] for g in groups])
    assert not y[:, 0].any()
    dist = np.linalg.norm(x[:, :, None] - x[:, None, :], axis=-1)
    scale = np.median(dist[:, *np.triu_indices(8, 1)], axis=1)
    dist = dist / np.where(scale > 1e-8, scale, 1.0)[:, None, None]
    if transport:
        coords = coordinates(dist)
    m = len(x)
    mass = np.ones((m, len(ARMS), 1))
    solved = np.zeros((m, len(ARMS)))
    values = []
    for k in range(4):
        sets = list(itertools.combinations(range(1, 8), k))
        h = np.array([(0,) + s for s in sets])
        pool = np.array([[i for i in range(1, 8) if i not in s] for s in sets])
        p, novelty = policies(dist, v, h, pool, strength)
        if transport:
            p = particles(coords, v, h, pool, p)
        trans = p * mass[:, :, :, None]
        if k == 0:
            diversity = (trans * novelty[:, None]).sum((2, 3))
        good = y[:, pool][:, None]
        solved += (trans * good).sum((2, 3))
        values.append(solved.copy())
        if k == 3:
            break
        idx = {s: i for i, s in enumerate(itertools.combinations(range(1, 8), k + 1))}
        mass = np.zeros((m, len(ARMS), len(idx)))
        failed = trans * (~good)
        for i, s in enumerate(sets):
            for j, c in enumerate(pool[i]):
                mass[:, :, idx[tuple(sorted((*s, c)))]] += failed[:, :, i, j]
        assert np.allclose(mass.sum(-1) + solved, 1.0)
    from math import comb

    for k, a in enumerate(values, 1):
        assert np.allclose(
            a[:, 0], [1 - comb(int(7 - n), k) / comb(7, k) for n in y.sum(1)]
        )
    return np.stack([values[0], values[1], values[3], diversity], axis=-1)


def report(scores):
    rng = np.random.default_rng(56)
    ix = rng.integers(len(scores), size=(10000, len(scores)))
    result = {"n": len(scores), "arms": {}, "paired_pp_at_4": {}}
    for i, a in enumerate(ARMS):
        result["arms"][a] = [*scores[:, i, :3].sum(0), scores[:, i, 3].mean()]
    for i, j in [(1, 0), (2, 0), (3, 0), (4, 0), (4, 3), (4, 1)]:
        delta = 100 * (scores[:, i, 2] - scores[:, j, 2])
        result["paired_pp_at_4"][ARMS[i] + " minus " + ARMS[j]] = [
            delta.mean(),
            *np.quantile(delta[ix].mean(1), [0.025, 0.975]),
        ]
    return result


def main(args):
    groups = synthetic(args.folder) if args.mode == "lean" else workbook(args.folder)
    test = [g for g in groups if not g[3][0]]
    scores = evaluate(test)
    summary = report(scores)
    moved = np.concatenate(
        [evaluate(test[i : i + 32], transport=True) for i in range(0, len(test), 32)]
    )
    summary["feature_flow"] = report(moved)
    summary["ceiling"] = sum(int(g[3].any()) for g in test)
    summary["strength_sensitivity"] = {
        str(s): report(evaluate(test, s))["arms"] for s in [0.5, 2.0]
    }
    if args.mode == "workbook":
        rotated = []
        ids = []
        for pid, x, v, y, _ in groups:
            for i in np.flatnonzero(~y):
                order = [i] + [j for j in range(8) if j != i]
                rotated.append((pid, x[order], v[order], y[order], None))
                ids.append(pid)
        all_scores = np.concatenate(
            [evaluate(rotated[i : i + 128]) for i in range(0, len(ids), 128)]
        )
        summary["all_starts"] = report(
            np.stack(
                [all_scores[np.array(ids) == pid].mean(0) for pid in sorted(set(ids))]
            )
        )
    rows = [
        {
            "id": g[0],
            "outcomes": g[3].astype(int).tolist(),
            "paths": g[4],
            "scores": dict(zip(ARMS, t.tolist())),
            "feature_flow": dict(zip(ARMS, z.tolist())),
        }
        for g, t, z in zip(test, scores, moved)
    ]
    args.out.mkdir(exist_ok=True, parents=True)
    for key, data in [("summary", summary), ("rows", rows)]:
        (args.out / f"{args.mode}_{key}.json").write_text(
            json.dumps(data, indent=2 if key == "summary" else None)
        )
    print(summary["arms"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["lean", "workbook"])
    parser.add_argument("folder", type=Path)
    parser.add_argument("out", type=Path)
    main(parser.parse_args())
