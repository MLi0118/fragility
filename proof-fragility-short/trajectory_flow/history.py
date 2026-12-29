"""History-conditioned restarts and matched endpoint regression."""

import argparse
import json
from pathlib import Path

import numpy as np
from lean_test import graph, lean, verify, walk
from workbook import fold, load

ROOT = Path(__file__).resolve().parent
ARMS = ["restart", "direct", "flow", "direct_last", "flow_last"]
K = 4


def condition(history, c, last=False):
    a = np.asarray(history[-1:] if last else history)
    return np.r_[a[-1].ravel(), a.mean(0).ravel(), len(a) / K, c]


class Restart:
    """Fit two random-feature networks using identical histories, noise, and targets."""

    def __init__(self, groups, seed):
        rng = np.random.default_rng(seed)
        examples = []
        for failures, successes, c in groups:
            if not len(failures) or not len(successes):
                continue
            for _ in range(12):
                h = int(rng.integers(1, 1 + min(len(failures), K)))
                history = [
                    failures[i] for i in rng.choice(len(failures), h, replace=False)
                ]
                examples.append(
                    (condition(history, c), successes[rng.integers(len(successes))])
                )
        a, y = map(np.array, zip(*examples))
        self.n = len(a)
        self.shape = y.shape[1:]
        y = y.reshape(len(y), -1)
        self.mean = y.mean(0)
        self.std = y.std(0).clip(0.25)
        y = (y - self.mean) / self.std
        self.center = a.mean(0)
        self.scale = a.std(0).clip(0.25)
        a = (a - self.center) / self.scale
        d = y.shape[1]
        self.W = rng.normal(size=(a.shape[1] + d + 1, 128)) / np.sqrt(d + a.shape[1])
        self.b = rng.normal(size=128) * 0.4
        i = np.repeat(np.arange(len(y)), 4)
        noise = rng.normal(size=(len(i), d))
        t = rng.random((len(i), 1))
        velocity = y[i] - noise
        self.beta = {}
        for name, z, target in [
            ("flow", noise + t * velocity, velocity),
            ("direct", noise, y[i]),
        ]:
            X = self.features(a[i], z, t)
            self.beta[name] = np.linalg.solve(
                X.T @ X + len(i) * 0.02 * np.eye(X.shape[1]), X.T @ target
            )

    def features(self, a, z, t):
        x = np.column_stack((a, z, 2 * t - 1))
        return np.column_stack((x, np.tanh(x @ self.W + self.b), np.ones(len(x))))

    def predict(self, histories, contexts, noise, arm):
        name = arm.split("_")[0]
        a = np.array(
            [
                condition(h, c, arm.endswith("_last"))
                for h, c in zip(histories, contexts)
            ]
        )
        a = (a - self.center) / self.scale
        z = noise.reshape(len(a), -1)
        if name == "direct":
            z = self.features(a, z, np.full((len(a), 1), 0.5)) @ self.beta[name]
        else:
            for k in range(12):
                z = (
                    z
                    + (
                        self.features(a, z, np.full((len(a), 1), k / 12))
                        @ self.beta[name]
                    )
                    / 12
                )
        return (self.mean + self.std * z).reshape((-1,) + self.shape)


def original(seed):
    # Advance the original RNG exactly as lean_test.py did, using archived cut lengths.
    rows = iter(
        json.loads((ROOT / "results" / f"lean_{seed}.json").read_text())["rows"]
    )
    test = np.random.default_rng(seed + 1)
    for i in range(240):
        g = graph(test)
        path, x, ok = walk(g, test)
        if ok:
            continue
        row = next(rows)
        assert row["graph"] == i
        initial_restart = walk(g, test)
        assert int(initial_restart[2]) == row["restart"]
        walk(g, test, path[: test.integers(6)])
        walk(g, test, path[: row["cut"]])
        yield i, g, path, x, initial_restart
    assert next(rows, None) is None


def synthetic(seed):
    rng = np.random.default_rng(seed)
    groups = []
    for _ in range(180):
        g = graph(rng)
        samples = [walk(g, rng) for _ in range(10)]
        groups.append(
            ([s[1] for s in samples if not s[2]], [s[1] for s in samples if s[2]], [])
        )
    model = Restart(groups, seed)
    cases = list(original(seed))
    rows = [{"seed": seed, "graph": i, "initial": path} for i, _, path, _, _ in cases]
    tasks = {}

    def record(i, path, success):
        key = (i, tuple(path))
        if key not in tasks:
            tasks[key] = (lean(cases[i][1], path), success)
        assert tasks[key][1] == success

    for i, case in enumerate(cases):
        record(i, case[2], False)
    noise = rng.normal(size=(K, len(cases), *model.shape))
    for arm in ARMS + ["lookahead"]:
        histories = [[case[3]] for case in cases]
        for row in rows:
            row[arm] = []
        for k in range(K):
            active = [
                i for i, r in enumerate(rows) if not r[arm] or not r[arm][-1]["ok"]
            ]
            if not active:
                break
            if arm in ARMS[1:]:
                targets = model.predict(
                    [histories[i] for i in active],
                    [[]] * len(active),
                    noise[k, active],
                    arm,
                )
            for j, i in enumerate(active):
                g = cases[i][1]
                if arm == "restart":
                    s = cases[i][4] if k == 0 else walk(g, rng)
                elif arm == "lookahead":
                    # Same local lookahead as lean_test, randomized ties on every restart.
                    target = np.zeros(model.shape)
                    target[:, 0] = noise[k, i, :, 0] > 0
                    target[:, 1] = 10
                    s = walk(g, rng, target=target)
                else:
                    s = walk(g, rng, target=targets[j])
                path, x, ok = s
                record(i, path, ok)
                rows[i][arm].append({"path": path, "ok": bool(ok)})
                if not ok:
                    histories[i].append(x)
    return rows, list(tasks.values())


def replay(data):
    d = load(data)
    result = []
    for f in range(5):
        groups = []
        for pid, p in d.items():
            if fold(pid) == f:
                continue
            groups.append(
                tuple(
                    [
                        [a["x"] for a in p["attempts"] if a["ok"] == ok]
                        for ok in (False, True)
                    ]
                    + [p["c"]]
                )
            )
        cases = [
            (pid, p)
            for pid, p in d.items()
            if fold(pid) == f and not p["attempts"][0]["ok"]
        ]
        for seed in (13, 31, 71):
            model = Restart(groups, seed)
            rng = np.random.default_rng(seed + f * 1000)
            reps = 10
            ids = cases * reps
            rows = [
                {"pid": pid, "seed": seed, "rep": i // len(cases)}
                for i, (pid, p) in enumerate(ids)
            ]
            noise = rng.normal(size=(K, len(ids), *model.shape))
            for arm in ARMS:
                histories = [[p["attempts"][0]["x"]] for _, p in ids]
                for r in rows:
                    r[arm] = []
                for k in range(K):
                    active = [
                        i
                        for i, r in enumerate(rows)
                        if not r[arm] or not r[arm][-1]["ok"]
                    ]
                    if arm != "restart":
                        targets = model.predict(
                            [histories[i] for i in active],
                            [ids[i][1]["c"] for i in active],
                            noise[k, active],
                            arm,
                        )
                    for j, i in enumerate(active):
                        attempts = ids[i][1]["attempts"]
                        pool = [
                            u
                            for u in range(1, 8)
                            if u not in [b["index"] for b in rows[i][arm]]
                        ]
                        if arm == "restart":
                            u = int(rng.choice(pool))
                        else:
                            dist = np.sum(
                                (
                                    np.stack([attempts[u]["x"] for u in pool])
                                    - targets[j]
                                )
                                ** 2,
                                axis=(1, 2),
                            )
                            u = pool[np.argmin(dist)]
                        a = attempts[u]
                        rows[i][arm].append({"index": u, "ok": bool(a["ok"])})
                        if not a["ok"]:
                            histories[i].append(a["x"])
            result.extend(rows)
    return result


def summarize(rows, arms):
    ids = {}
    for r in rows:
        key = r.get("pid", (r["seed"], r.get("graph")))
        ids.setdefault(key, []).append(r)
        for a in ("direct", "flow"):
            assert r[a][0] == r[a + "_last"][0]
    rng = np.random.default_rng(0)
    ix = rng.integers(len(ids), size=(10000, len(ids)))
    summary = {"n": len(ids)}
    for k in [1, 2, 4]:
        scores = {
            a: np.array(
                [
                    np.mean([any(b["ok"] for b in r[a][:k]) for r in group])
                    for group in ids.values()
                ]
            )
            for a in arms
        }
        s = {a: float(v.sum()) for a, v in scores.items()}
        for a, b in [
            ("flow", "restart"),
            ("flow", "direct"),
            ("flow", "flow_last"),
            ("direct", "direct_last"),
        ]:
            diff = scores[a] - scores[b]
            s[a + " vs " + b] = [
                100 * diff.mean(),
                *np.quantile(diff[ix].mean(1) * 100, [0.025, 0.975]),
            ]
        summary[k] = s
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["lean", "workbook"])
    p.add_argument("folder", type=Path, help="Lean scratch directory or Workbook data")
    p.add_argument("out", type=Path)
    args = p.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    rows = []
    if args.mode == "lean":
        tasks = []
        for seed in (13, 31, 71):
            r, t = synthetic(seed)
            rows.extend(r)
            tasks.extend(t)
        s = summarize(rows, ARMS + ["lookahead"])
        print("Checking", len(tasks), "distinct scripts", flush=True)
        verify(tasks, args.folder, "leanprover/lean4:v4.36.0-rc1")
        s["checked"] = len(tasks)
    else:
        rows = replay(args.folder)
        s = summarize(rows, ARMS)
    for ext, obj in [("summary", s), ("rows", rows)]:
        (args.out / f"{args.mode}_{ext}.json").write_text(json.dumps(obj))
    print(s)
