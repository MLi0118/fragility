"""DeepSeek CPU restart study. Each output line is one resumable, paired batch item.

Pseudocode:
    train token scores without the test theorem's fold
    for retry in 1..4:
        for each unsolved (theorem, policy):
            restart from the statement with that policy's failures as context
            decode until EOS, closing fence or token limit
            verify the indented body and audit accepted axioms with Lean
            save completion, cost and outcome before updating the history
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from prover import corpus, fold, train
from tokenizers import Tokenizer

p = argparse.ArgumentParser()
p.add_argument("team", type=Path)
p.add_argument("out", type=Path)
p.add_argument("--data", type=Path, default=Path("data"))
p.add_argument("--limit", type=int, default=0)
p.add_argument("--cap", type=int, default=1024)
p.add_argument("--seed", type=int, default=41)
p.add_argument("--rounds", type=int, default=4)
p.add_argument("--slots", type=int, default=12)
p.add_argument("--threads", type=int, default=10)
p.add_argument("--pilot", action="store_true")
args = p.parse_args()
sys.path.append(str(args.team.resolve()))
from verifier import Pool

rt = args.team / "runtime"
tok = Tokenizer.from_file(str(rt / "deepseek-prover/tokenizer.json"))


def encode(s):
    return tok.encode(s, add_special_tokens=False).ids


assert (
    tok.decode(encode("\n  have h : 1 = 1 := by rfl\n"))
    == "\n  have h : 1 = 1 := by rfl\n"
)
fence = encode("```")
fence = fence[0] if len(fence) == 1 else -1
data = corpus(args)
values = train(data, encode)
with open("values.tsv.tmp", "w") as f:
    for k, table in enumerate(values):
        for token, score in table.items():
            print(k, token, score, file=f)
os.replace("values.tsv.tmp", "values.tsv")
arms = ["restart", "diversity", "repulsive", "value", "combined", "temp14"]
jobs = [pid for pid, d in data.items() if not d["attempts"][0]["ok"]]
jobs.sort(key=lambda pid: hashlib.sha256(("restart41" + pid).encode()).digest())
if args.pilot:
    jobs = sorted(jobs, key=lambda pid: len(data[pid]["stmt"]))[:2]
if args.limit:
    jobs = jobs[: args.limit]
args.out.mkdir(exist_ok=True)
cfg = args.out / "config.json"
spec = {
    "seed": args.seed,
    "cap": args.cap,
    "rounds": args.rounds,
    "jobs": jobs,
    "arms": arms,
}
if cfg.exists():
    assert json.loads(cfg.read_text()) == spec
else:
    cfg.write_text(json.dumps(spec))
log = args.out / "rows.jsonl"
prior = {}
if log.exists():
    for line in log.read_text().splitlines():
        r = json.loads(line)
        prior[r["pid"], r["arm"], r["round"]] = r
print("jobs", len(jobs), "done", len(prior), "fence", fence, flush=True)
start = time.monotonic()
with Pool(1) as pool, log.open("a") as handle:

    def check(pid, body):
        try:
            result = pool.check(data[pid]["stmt"], body, timeout=60)
            return (
                "pass"
                if result["ok"]
                else "rejected"
                if result.get("rejected")
                else "failed"
            )
        except RuntimeError as exc:
            if "Lean worker exited or timed out" in str(exc):
                return "worker_limit"
            raise
        except (
            TimeoutError,
            EOFError,
            BrokenPipeError,
            subprocess.TimeoutExpired,
        ) as exc:
            return type(exc).__name__

    if args.pilot:
        for pid, d in data.items():
            good = next((a for a in d["attempts"] if a["ok"]), None)
            if good:
                print(
                    "known proof",
                    pid,
                    check(pid, good["code"][len(d["stmt"]) :].strip("\n")),
                    flush=True,
                )
                break
    with subprocess.Popen(
        ["./decoder", str(rt / "deepseek-q8.gguf"), str(args.slots), str(args.threads)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
        stderr=(args.out / "decoder.log").open("a"),
    ) as proc:
        try:
            for k in range(args.rounds):
                batch = []
                for pid in jobs:
                    d = data[pid]
                    stmt = d["stmt"]
                    prompt = encode(
                        "Complete the following Lean 4 code:\n\n```lean4\n" + stmt
                    )
                    assert len(prompt) + args.cap <= 2048
                    first = encode(d["attempts"][0]["code"][len(stmt) :])
                    seed = int(
                        hashlib.sha256(f"{args.seed}/{pid}/{k}".encode()).hexdigest()[
                            :8
                        ],
                        16,
                    )
                    for i, arm in enumerate(arms):
                        if (pid, arm, k) in prior:
                            continue
                        hist = [
                            prior[pid, arm, j]
                            for j in range(k)
                            if (pid, arm, j) in prior
                        ]
                        if any(r["status"] == "pass" for r in hist):
                            continue
                        assert len(hist) == k
                        paths = [first] + [r["ids"] for r in hist]
                        batch.append(
                            (
                                pid,
                                arm,
                                [seed, args.cap, len(prompt), *prompt],
                                [
                                    i,
                                    fold(pid),
                                    fence,
                                    1,
                                    len(paths),
                                    *[v for path in paths for v in [len(path), *path]],
                                ],
                            )
                        )
                if not batch:
                    continue
                print(len(batch), file=proc.stdin)
                for col in (2, 3):
                    for item in batch:
                        print(*item[col], file=proc.stdin)
                proc.stdin.flush()
                for _ in batch:
                    line = proc.stdout.readline()
                    if not line:
                        raise RuntimeError("Decoder stopped. Check decoder.log")
                    index, *ids = map(int, line.split())
                    pid, arm = batch[index][:2]
                    body = tok.decode(ids).split("```")[0].strip("\n").rstrip()
                    status = check(pid, body)
                    r = {
                        "pid": pid,
                        "arm": arm,
                        "round": k,
                        "status": status,
                        "cost": len(ids),
                        "ids": ids,
                        "body": body,
                    }
                    assert (pid, arm, k) not in prior
                    prior[pid, arm, k] = r
                    print(json.dumps(r), file=handle, flush=True)
                    print(
                        len(prior),
                        pid,
                        arm,
                        k,
                        status,
                        len(ids),
                        round(time.monotonic() - start),
                        flush=True,
                    )
                subprocess.run(
                    [sys.executable, "summarize.py", str(args.out)], check=True
                )
        except BaseException:
            proc.terminate()
            raise
        finally:
            proc.stdin.close()
