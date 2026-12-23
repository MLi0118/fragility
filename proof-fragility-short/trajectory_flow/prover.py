"""Token-level restart experiments. Core mode uses constrained Qwen; Workbook uses DeepSeek."""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from generation import ARMS, draw, steer, summarize
from workbook import fold


def core_problem(i):
    rng = np.random.default_rng([1805, i])
    f = int(rng.integers(4))
    a = int(rng.integers(4))
    statement = "example (A B C D P Q : Prop) (a : A) (b : B) (c : C) (d : D)"
    for j, name in enumerate("fghk"):
        domain = "ABCD"[a if j == f else int(rng.integers(4))]
        statement += f" ({name} : {domain} → {'P' if j == f else 'Q'})"
    return statement + " : P := by", "fghk"[f] + " " + "abcd"[a]


def corpus(args):
    data = {}
    for file in ["ds_harvest.json", "ds_harvest2.json"]:
        block = json.loads((args.data / file).read_text())
        assert not data.keys() & block.keys()
        data.update(block)
    return data


def train(data, encode):
    # Smoothed log-rate ratio of token use by successful vs failed completions.
    counts = [[Counter(), Counter()] for _ in range(5)]
    for pid, p in data.items():
        for a in p["attempts"]:
            counts[fold(pid)][int(a["ok"])].update(
                set(encode(a["code"][len(p["stmt"]) :]))
            )
    values = []
    for k in range(5):
        bad, good = [
            sum((c[j] for i, c in enumerate(counts) if i != k), Counter())
            for j in (0, 1)
        ]
        ratio = sum(bad.values()) / max(1, sum(good.values()))
        values.append(
            {
                t: float(np.clip(np.log((good[t] * ratio + 20) / (bad[t] + 20)), -2, 2))
                for t in bad.keys() | good.keys()
            }
        )
    return values


def contexts(history):
    result = defaultdict(Counter)
    for h in history:
        for gram in set(zip(h, h[1:], h[2:], h[3:])):
            result[gram[:3]][gram[3]] += 1
    return result


def select(ids, base, prefix, history, arm, value, u, strength, core, index=None):
    # Compare aligned prefix actions in core and repeated three-token contexts in Workbook.
    penalty = Counter()
    if core:
        for h in history:
            if h[: len(prefix)] == prefix and len(h) > len(prefix):
                penalty[h[len(prefix)]] += 1
    elif len(prefix) >= 3:
        penalty = index.get(tuple(prefix[-3:]), Counter())
    costs = np.asarray([penalty[i] for i in ids]) / max(len(history), 1)
    val = np.asarray([value.get(i, 0.0) for i in ids])
    logits = steer(base, costs, val, arm, strength)
    return int(ids[draw(logits, u)])


def core_verify(items, folder):
    # Only fixed identifiers are admitted. Separate declarations prevent cross-example reuse.
    folder.mkdir(exist_ok=True, parents=True)
    for j in range(0, len(items), 80):
        batch = items[j : j + 80]
        src = folder / f"proofs{j}.lean"
        assert all(re.fullmatch("[fghk] [abcd]", a) for _, a in batch)
        src.write_text(
            "set_option linter.unusedVariables false\n"
            + "\n".join(s + " exact " + a for s, a in batch)
            + "\n"
        )
        p = subprocess.run(
            ["lean", "+leanprover/lean4:v4.36.0-rc1", str(src)],
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
        assert p.returncode in (0, 1)
        errors = {
            int(i) - 2
            for i in re.findall(r"\.lean:(\d+):\d+: error", p.stdout + p.stderr)
        }
        assert bool(errors) == bool(p.returncode) and all(
            0 <= i < len(batch) for i in errors
        )
        for i in range(len(batch)):
            yield i not in errors


class Decoder:
    def __init__(self, args):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.torch = torch
        self.args = args
        self.tok = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
        self.core = args.mode == "core"
        if not self.core:
            from tokenizers import Tokenizer

            self.raw = Tokenizer.from_file(str(args.model / "tokenizer.json"))
            s = "\n  have h : 1 = 1 := by rfl\n"
            assert self.decode(self.encode(s)) == s
        self.model = (
            AutoModelForCausalLM.from_pretrained(
                args.model,
                local_files_only=True,
                dtype={
                    "cpu": torch.float32,
                    "cuda": torch.bfloat16,
                    "mps": torch.float16,
                }[args.device],
            )
            .to(args.device)
            .eval()
        )
        self.cache = {}

    def encode(self, s):
        if self.core:
            return self.tok.encode(s, add_special_tokens=False)
        return self.raw.encode(s, add_special_tokens=False).ids

    def decode(self, ids):
        return self.tok.decode(ids) if self.core else self.raw.decode(ids)

    def prompt(self, stmt):
        if not self.core:
            return self.encode(
                "Complete the following Lean 4 code:\n\n```lean4\n" + stmt
            )
        question = (
            "Complete this Lean 4 proof with exactly one function and one argument. Return just the proof.\n"
            + stmt
        )
        s = self.tok.apply_chat_template(
            [{"role": "user", "content": question}],
            tokenize=False,
            add_generation_prompt=True,
        )
        return self.encode(s + "exact")

    def forward(self, inputs, past=None):
        t = self.torch
        with t.inference_mode():
            out = self.model(
                input_ids=t.tensor(inputs, device=self.args.device),
                past_key_values=past,
                use_cache=True,
                logits_to_keep=1,
            )
        return out.logits[:, -1].float(), out.past_key_values

    def core_cache(self, jobs):
        # All possible length-one prefixes. Compute each distinct logit vector once.
        ids = [[self.encode(" " + ch) for ch in abc] for abc in ("fghk", "abcd")]
        assert all(len(t) == 1 for row in ids for t in row)
        self.allowed = [[t[0] for t in row] for row in ids]
        bylen = {}
        for pid, stmt in jobs:
            prompt = self.prompt(stmt)
            for pre in [()] + [(i,) for i in self.allowed[0]]:
                bylen.setdefault(len(prompt) + len(pre), []).append(
                    (pid, pre, prompt + list(pre))
                )
        for group in bylen.values():
            for start in range(0, len(group), self.args.batch):
                block = group[start : start + self.args.batch]
                logits, _ = self.forward([t[2] for t in block])
                print("Qwen batch", start, "of", len(group), flush=True)
                for j, (pid, pre, _) in enumerate(block):
                    self.cache[pid, pre] = (
                        logits[j, self.allowed[len(pre)]].cpu().numpy()
                    )
        print("Cached", len(self.cache), "Qwen prefixes", flush=True)

    def generate(self, pid, stmt, history, arm, value, rng, cap):
        prefix = []
        past = None
        index = {} if self.core else contexts(history)
        prompt = self.prompt(stmt)
        if not self.core and len(prompt) + cap > self.args.context:
            raise ValueError(f"Context overflow: {pid}")
        for step in range(cap):
            if self.core:
                ids = self.allowed[step]
                base = self.cache[pid, tuple(prefix)]
            else:
                logits, past = self.forward(
                    [prompt if step == 0 else prefix[-1:]], past
                )
                scores, indices = logits[0].topk(64)
                base = scores.cpu().numpy().astype(float)
                ids = indices.cpu().tolist()
                # Keep a fixed base nucleus before steering.
                probs = np.exp(base - base.max())
                probs /= probs.sum()
                n = min(len(ids), 1 + int(np.searchsorted(probs.cumsum(), 0.95)))
                ids = ids[:n]
                base = base[:n]
            token = select(
                ids,
                base,
                prefix,
                history,
                arm,
                value,
                rng.random(),
                self.args.strength,
                self.core,
                index,
            )
            prefix.append(token)
            if not self.core and (
                token == self.tok.eos_token_id or "```" in self.decode(prefix[-5:])
            ):
                break
        return prefix


def core_jobs(n):
    seen = {core_problem(i)[0] for i in range(1000, 1180)}
    jobs = []
    for i in range(n):
        stmt = core_problem(i)[0]
        if stmt not in seen:
            jobs.append((str(i), stmt))
            seen.add(stmt)
    return jobs


def run(args):
    core = args.mode == "core"
    if core:
        jobs = core_jobs(args.limit or 48)
    else:
        data = corpus(args)
        jobs = [
            (pid, p["stmt"]) for pid, p in data.items() if not p["attempts"][0]["ok"]
        ]
        if args.limit:
            jobs = jobs[: args.limit]
    if args.plan:
        print(len(jobs), "jobs", len(jobs) * 5 * 4, "maximum completions", flush=True)
        return
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "config.json").write_text(json.dumps(vars(args), default=str, indent=2))
    decoder = Decoder(args)
    if core:
        decoder.core_cache(jobs)
        # Independent training examples of the same grammar estimate marginal token utility.
        trainset = {}
        for i in range(1000, 1180):
            solution = core_problem(i)[1]
            trainset[str(i)] = {
                "stmt": "",
                "attempts": [
                    {"code": " " + f + " " + x, "ok": f + " " + x == solution}
                    for f in "fghk"
                    for x in "abcd"
                ],
            }
        values = train(trainset, decoder.encode)
    else:
        sys.path[:0] = [str(args.src.resolve()), str(Path.cwd() / "lean_compiler")]
        from exp10 import ok, strip_header, verify_batch

        values = train(data, decoder.encode)
    rows = []
    for pid, stmt in jobs:
        rng = np.random.default_rng(
            [args.seed, int(hashlib.sha256(pid.encode()).hexdigest()[:8], 16)]
        )
        if core:
            first = decoder.generate(pid, stmt, [], "restart", {}, rng, 2)
        else:
            first = decoder.encode(data[pid]["attempts"][0]["code"][len(stmt) :])
        rows.append(dict(pid=pid, initial=first, **{a: [] for a in ARMS}))
    checked = 0
    if core:
        batch = [
            (s, decoder.decode(r["initial"]).strip()) for (_, s), r in zip(jobs, rows)
        ]
        passed = list(core_verify(batch, args.out / "initial"))
        assert passed == [
            body == core_problem(int(i))[1] for (i, _), (_, body) in zip(jobs, batch)
        ]
        checked += len(batch)
        rows = [r for r, success in zip(rows, passed) if not success]
    if not rows:
        raise ValueError("No initial failures")
    statements = dict(jobs)
    for k in range(4):
        requests = {}
        for r in rows:
            pid = r["pid"]
            stmt = statements[pid]
            seed = [
                args.seed,
                k + 1,
                int(hashlib.sha256(pid.encode()).hexdigest()[:8], 16),
            ]
            for arm in ARMS:
                attempts = r[arm]
                if attempts and attempts[-1]["ok"]:
                    continue
                remaining = args.budget - sum(a["cost"] for a in attempts)
                if remaining < (2 if core else 1):
                    continue
                path = decoder.generate(
                    pid,
                    stmt,
                    [r["initial"]] + [a["path"] for a in attempts],
                    arm,
                    values[fold(pid)],
                    np.random.default_rng(seed),
                    2 if core else min(remaining, args.tokens),
                )
                body = (
                    decoder.decode(path).split("```")[0].strip()
                    if core
                    else decoder.decode(path).split("```")[0].rstrip()
                )
                trial = {"path": path, "body": body, "cost": len(path)}
                attempts.append(trial)
                requests.setdefault((pid, body), []).append(trial)
        if not requests:
            break
        if core:
            flags = list(
                core_verify(
                    [(statements[pid], body) for pid, body in requests],
                    args.out / f"round{k}",
                )
            )
            assert flags == [
                body == core_problem(int(pid))[1] for pid, body in requests
            ]
        else:
            tasks = []
            for j, (pid, body) in enumerate(requests):
                code = statements[pid] + ("" if body.startswith("\n") else "\n") + body
                tasks.append((str(j), strip_header(code)))
            result = verify_batch(tasks, args.workers, 120)
            if any(
                key not in result
                or not result[key]
                or result[key].get("system_errors") is not None
                for key, _ in tasks
            ):
                raise RuntimeError(
                    "Missing verification or system error. Inspect REPL setup before scoring."
                )
            flags = [bool(ok(result[key])) for key, _ in tasks]
        assert len(flags) == len(requests)
        checked += len(flags)
        for trials, flag in zip(requests.values(), flags):
            for trial in trials:
                trial["ok"] = flag
        (args.out / "rows.json").write_text(json.dumps(rows))
        s = summarize(rows)
        s.update(rounds=k + 1, verified=checked, initial_jobs=len(jobs))
        (args.out / "summary.json").write_text(json.dumps(s, indent=2))
        print("Round", k + 1, {a: s["arms"][a]["solves"][-1] for a in ARMS}, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["core", "workbook"])
    p.add_argument("model", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument(
        "--data", type=Path, default=Path(__file__).resolve().parents[1] / "data"
    )
    p.add_argument(
        "--src", type=Path, default=Path(__file__).resolve().parents[1] / "src"
    )
    p.add_argument("--device", default="cuda")
    p.add_argument("--plan", action="store_true")
    for name, v in [
        ("limit", 0),
        ("seed", 41),
        ("batch", 8),
        ("tokens", 1024),
        ("budget", 4096),
        ("workers", 12),
        ("context", 4096),
    ]:
        p.add_argument("--" + name, type=int, default=v)
    p.add_argument("--strength", type=float, default=1.0)
    run(p.parse_args())
