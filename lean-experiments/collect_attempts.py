"""Fixed-order validation sampling. Store raw outputs before parsing or checking."""
import argparse
import json
import os
from pathlib import Path
import time

from dataset import ROOT, digest, problems


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    tmp.replace(path)


def signature(*names):
    return {n: digest((ROOT / n).read_text()) for n in names}


def pin(path, config):
    if path.exists():
        if json.loads(path.read_text()) != config:
            raise ValueError(f"Run configuration changed: use a fresh directory for {path}")
    else:
        save(path, config)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    p.add_argument("--count", type=int, default=30)
    p.add_argument("--attempts", type=int, default=2)
    p.add_argument("--group", type=int, default=1)
    p.add_argument("--limit", type=int, default=768)
    p.add_argument("--temperature", type=float, default=.7)
    p.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    p.add_argument("--seed", type=int, default=2026)
    a = p.parse_args()
    rows = problems()
    if not (1 <= a.count <= len(rows) and min(a.attempts,a.group,a.limit) > 0 and a.temperature > 0):
        p.error("Invalid sampling settings")
    checks = [json.loads(x) for x in (ROOT/"runs/preflight.jsonl").read_text().splitlines()]
    if [c["problem_id"] for c in checks if c["ok"]] != [r["problem_id"] for r in rows]:
        raise RuntimeError("Run python3 dataset.py > runs/preflight.jsonl first")
    from generate import Prover, DEFAULT
    import torch
    import transformers
    model = str(Path(os.environ.get("PROVER_DIR", DEFAULT)).resolve())
    config = dict(vars(a), run=str(a.run), model=model, torch=torch.__version__,
                  transformers=transformers.__version__, split="valid",
                  code=signature("dataset.py", "generate.py", "collect_attempts.py"),
                  problems=rows[:a.count])
    pin(a.run/"manifest.json", config)
    prover = None
    for start in range(0, a.count, a.group):
        path = a.run / f"batch-{start:03}.json"
        if path.exists():
            continue
        if prover is None:
            prover = Prover(a.device)
        batch = [(r, i) for r in rows[start:min(start+a.group,a.count)] for i in range(a.attempts)]
        seed = a.seed + start
        before = time.monotonic()
        outputs = prover.batch([(r["statement"], "") for r,i in batch], a.limit, a.temperature, seed)
        draws = [dict(problem_id=r["problem_id"], attempt=i, **o)
                 for (r,i),o in zip(batch,outputs,strict=True)]
        save(path, dict(seed=seed, draws=draws, elapsed=time.monotonic()-before))
        print(path, [o["generated_tokens"] for o in outputs], flush=True)


if __name__ == "__main__":
    main()
