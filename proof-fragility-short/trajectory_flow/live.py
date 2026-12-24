"""Fresh Lean Workbook generation. Run from the configured optimizing-lean-agents root."""

import argparse
import json
import random
import sys
from pathlib import Path

import numpy as np
from workbook import encode, fit, fold, lines, load, point


def plan(data, seed):
    d = load(data)
    rng = random.Random(seed)
    jobs = []
    for k in range(5):
        model, _ = fit(d, k)
        for pid, p in d.items():
            if fold(pid) != k:
                continue
            a = p["attempts"][0]
            if a["ok"]:
                continue
            body = lines(a["code"])
            y = model.predict([a["x"]], [p["c"]])[0]
            cut = point(a["x"], y, len(body))
            jobs.append(
                (
                    pid,
                    p["stmt"],
                    body,
                    y,
                    {
                        "restart": 0,
                        "random": rng.randrange(max(1, len(body))),
                        "flow": cut,
                    },
                )
            )
    return jobs


def run(args):
    jobs = plan(args.data, args.seed)
    if args.limit:
        jobs = jobs[: args.limit]
    print(
        len(jobs),
        "failed attempts;",
        sum(bool(j[-1]["flow"]) for j in jobs),
        "nonzero flow cuts",
    )
    if args.dry_run:
        return
    sys.path[:0] = [str(args.src.resolve()), str(Path.cwd() / "lean_compiler")]
    from exp10 import verify_batch
    from exp_ds import MODEL, Gen, RawTok, build_prompt, find_tokenizer_json
    from vllm import LLM

    class LocalGen(Gen):
        # Restrict verification to this batch. Do not terminate unrelated REPLs.
        def _verify_chunked(self, tasks, chunk=600):
            result = verify_batch(tasks, self.workers, self.timeout)
            if any(name not in result for name, _ in tasks):
                raise RuntimeError("Missing verifier response")
            return result

    tok = RawTok(find_tokenizer_json())
    ctx = 4096
    llm = LLM(
        model=MODEL,
        seed=args.seed,
        tensor_parallel_size=1,
        max_model_len=ctx,
        gpu_memory_utilization=args.memory,
    )
    gen = LocalGen(llm, tok, args.workers, args.timeout)
    with args.out.open("x") as f:
        for b in range(0, len(jobs), args.batch):
            batch = jobs[b : b + args.batch]
            req = []
            meta = {}
            for pid, h, body, y, cuts in batch:
                if len(tok.encode(build_prompt(h, []))) + args.tokens > ctx:
                    raise ValueError(f"Header too long for {pid}")
                for j in set(cuts.values()):
                    if len(tok.encode(build_prompt(h, body[:j]))) + args.tokens > ctx:
                        for arm in cuts:
                            if cuts[arm] == j:
                                cuts[arm] = 0
                for j in sorted(set(cuts.values())):
                    key = f"{pid}_{j}"
                    req.append((key, h, body[:j]))
                    meta[key] = (
                        pid,
                        j,
                        y,
                        encode(body),
                        [arm for arm in cuts if cuts[arm] == j],
                    )
            outputs = gen.sample(req, args.k, args.tokens)
            for key, _, _ in req:
                pid, j, y, x, arms = meta[key]
                samples = outputs[key]
                assert len(samples) == args.k
                distances = [
                    float(np.mean((encode(lines(s["code"])) - y) ** 2)) for s in samples
                ]
                delta = np.stack([encode(lines(s["code"])) - x for s in samples])
                direction = np.sum(delta * (y - x), axis=(1, 2)) / (
                    np.linalg.norm(delta, axis=(1, 2)) + 1e-8
                )
                record = {
                    "pid": pid,
                    "seed": args.seed,
                    "cut": j,
                    "arms": arms,
                    "samples": samples,
                    "guided": np.argsort(distances).tolist(),
                    "direction": np.argsort(-direction).tolist(),
                }
                f.write(json.dumps(record) + "\n")
            f.flush()
    summarize(args.out)


def summarize(path):
    rows = {}
    for line in path.read_text().splitlines():
        r = json.loads(line)
        for arm in r["arms"]:
            for mode in ("raw", "guided", "direction"):
                s = r["samples"]
                order = range(len(s)) if mode == "raw" else r[mode]
                first = next(
                    (i + 1 for i, j in enumerate(order) if s[j]["ok"]), len(s) + 1
                )
                rows.setdefault((arm, mode), []).append(
                    (first, sum(a["ntok"] for a in s), len(s))
                )
    for a, data in sorted(rows.items()):
        print(
            a,
            len(data),
            "solved@1",
            sum(i == 1 for i, _, k in data),
            "solved@K",
            sum(i <= k for i, _, k in data),
            "all generated tokens",
            sum(t for _, t, _ in data),
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("data", type=Path)
    p.add_argument("src", type=Path)
    p.add_argument("out", type=Path)
    for name, value in {
        "seed": 13,
        "limit": 0,
        "k": 4,
        "workers": 12,
        "timeout": 120,
        "batch": 8,
        "tokens": 1024,
    }.items():
        p.add_argument("--" + name, type=int, default=value)
    p.add_argument("--memory", type=float, default=0.70)
    p.add_argument("--dry-run", action="store_true")
    run(p.parse_args())
