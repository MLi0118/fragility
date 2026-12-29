"""Controlled Lean core experiment on proof search through layered implication graphs."""

import argparse
import json
import re
import subprocess
from pathlib import Path

import numpy as np
from flow import Transport
from workbook import point

D, W = 6, 6


def graph(rng):
    # Each node has two outgoing implications. Terminal facts are a random subset.
    edges = [
        [[int(j) for j in rng.choice(W, 2, replace=False)] for i in range(W)]
        for t in range(D)
    ]
    facts = set(map(int, rng.choice(W, 2, replace=False)))

    # Two-hop local lookahead is available to all decoders.
    def score(t, i):
        if t == D:
            return int(i in facts)
        if t < D - 1:
            return 0
        return np.mean([score(t + 1, j) for j in edges[t][i]])

    features = np.array(
        [
            [
                [
                    [a, score(t + 1, j), score(t + 1, j) - score(t + 1, js[1 - a])]
                    for a, j in enumerate(js)
                ]
                for js in layer
            ]
            for t, layer in enumerate(edges)
        ]
    )
    return edges, facts, features


def walk(g, rng, prefix=(), target=None, greedy=False):
    edges, facts, feat = g
    path = []
    rows = []
    i = 0
    for t in range(D):
        f = feat[t, i]
        if t < len(prefix):
            a = prefix[t]
        elif greedy:
            a = int(np.argmax(f[:, 1]))
        elif target is None:
            a = int(rng.integers(2))
        else:
            a = int(np.argmin(np.sum((f - target[t]) ** 2, axis=1)))
        rows.append(f[a])
        path.append(a)
        i = edges[t][i][a]
    return path, np.array(rows), i in facts


def lean(g, path):
    edges, facts, _ = g
    # All arms get exactly the same theorem.
    props = " ".join(f"p{t}_{i}" for t in range(D + 1) for i in range(W))
    hdr = f"example ({props} : Prop)"
    i = 0
    script = []
    for t, a in enumerate(path):
        for u in range(W):
            for b, j in enumerate(edges[t][u]):
                hdr += f" (h{t}_{u}_{b} : p{t + 1}_{j} → p{t}_{u})"
        script.append(f"apply h{t}_{i}_{a}")
        i = edges[t][i][a]
    for j in sorted(facts):
        hdr += f" (f{j} : p{D}_{j})"
    return hdr + " : p0_0 := by " + "; ".join(script + ["assumption"])


def verify(tasks, folder, toolchain):
    folder.mkdir(exist_ok=True, parents=True)
    for start in range(0, len(tasks), 100):
        chunk = tasks[start : start + 100]
        src = folder / f"Batch{start}.lean"
        src.write_text(
            "set_option linter.unusedVariables false\n"
            + "\n".join(t[0] for t in chunk)
            + "\n"
        )
        p = subprocess.run(
            ["lean", "+" + toolchain, str(src)],
            check=False,
            text=True,
            capture_output=True,
            timeout=120,
        )
        log = p.stdout + p.stderr
        errors = set()
        for line in log.splitlines():
            if "error" in line.lower():
                m = re.search(r"\.lean:(\d+):\d+: error: .*assumption.*failed", line)
                if not m:
                    raise RuntimeError(line)
                errors.add(int(m[1]) - 2)
        assert p.returncode == int(bool(errors)), log[:300]
        assert errors == {j for j, t in enumerate(chunk) if not t[1]}, log[:300]


def run(args):
    rng = np.random.default_rng(args.seed)
    pairs = []
    for _ in range(180):
        g = graph(rng)
        samples = [walk(g, rng) for _ in range(10)]
        for _, x, ok in samples:
            good = [s[1] for s in samples if s[2]]
            if not ok and good:
                pairs.append((x, good[rng.integers(len(good))], [1]))
    m = Transport(*zip(*pairs))
    rows = []
    tasks = []
    test = np.random.default_rng(args.seed + 1)
    for i in range(args.n):
        g = graph(test)
        path, x, ok = walk(g, test)
        if ok:
            continue
        y = m.predict([x], [[1]])[0]
        j = point(x, y, D)
        attempts = {
            "initial": (path, x, ok),
            "restart": walk(g, test),
            "random_cut": walk(g, test, path[: test.integers(D)]),
            "flow_cut_random": walk(g, test, path[:j]),
            "flow": walk(g, test, path[:j], y),
            "flow_restart": walk(g, test, (), y),
            "greedy": walk(g, test, greedy=True),
        }
        row = {"graph": i, "cut": j}
        for arm, (a, _, success) in attempts.items():
            tasks.append((lean(g, a), success))
            row[arm] = int(success)
        rows.append(row)
    verify(tasks, args.scratch, args.toolchain)
    res = {
        "seed": args.seed,
        "graphs": args.n,
        "failed": len(rows),
        "checked": len(tasks),
        "pairs": len(pairs),
        "solves": {a: sum(r[a] for r in rows) for a in attempts},
        "cuts": np.bincount([r["cut"] for r in rows], minlength=D).tolist(),
    }
    args.out.mkdir(exist_ok=True, parents=True)
    (args.out / f"lean_{args.seed}.json").write_text(
        json.dumps({"summary": res, "rows": rows}, indent=2)
    )
    print(res)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path)
    p.add_argument("scratch", type=Path)
    p.add_argument("--seed", type=int, default=13)
    p.add_argument("--n", type=int, default=240)
    p.add_argument("--toolchain", default="leanprover/lean4:v4.36.0-rc1")
    run(p.parse_args())
