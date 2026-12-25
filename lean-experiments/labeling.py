"""Operational first loss of recoverability. Never sample after the final step."""
from collections import Counter
from pathlib import Path
import json

from collect_attempts import save
from dataset import digest
from parsing import evaluate


def boundary(n, probe, audit=True):
    """probe(i, round) returns successes or None for an unusable probe batch."""
    if n < 1:
        raise ValueError("No steps")
    counts = {n: 0}
    fresh = {}
    result = dict(n=n, status="unrecoverable", primary=counts, fresh=fresh,
                  binary=None, exhaustive=None, fragile=None, audited=audit)

    def test(i):
        if i not in counts:
            counts[i] = probe(i, "primary")
        return bool(counts[i])

    lo, hi = 0, n
    if test(0):
        while hi - lo > 1:
            mid = (lo + hi)//2
            if test(mid):
                lo = mid
            else:
                hi = mid
        result["binary"] = hi
    if audit:
        for i in range(1, n):
            test(i)
    if None in counts.values():
        return dict(result, status="unusable_probe")
    if audit:
        first = next(i for i in range(n+1) if not counts[i])
        if first:
            result["exhaustive"] = first
        if any(counts[i] for i in range(first+1, n)):
            return dict(result, status="nonmonotone")
    if not counts[0]:
        return result
    for i in (lo, hi):
        if i < n:
            fresh[i] = probe(i, "fresh")
    if None in fresh.values():
        return dict(result, status="unusable_probe")
    if not fresh[lo] or fresh.get(hi):
        return dict(result, status="unstable")
    return dict(result, status="accepted", fragile=hi)


def split_at(steps, i):
    if not 0 <= i < len(steps):
        raise ValueError("No probe allowed at the full failed proof")
    prefix = "".join(s["text"] for s in steps[:i])
    suffix = "".join(s["text"] for s in steps[i:])
    return prefix, suffix


def cap(remaining):
    return min(2048, max(256, 2*remaining))


class Sampler:
    def __init__(self, prover, pool, directory, sample, microbatch):
        self.prover = prover
        self.pool = pool
        self.directory = Path(directory)
        self.sample = sample
        self.microbatch = microbatch

    def __call__(self, i, phase):
        s = self.sample
        prefix, suffix = split_at(s["steps"], i)
        if prefix + suffix != s["body"]:
            raise ValueError("Corrupt spans")
        limit = cap(len(self.prover.ids(suffix)))
        outcomes = Counter()
        for start in range(0, 8, self.microbatch):
            size = min(self.microbatch, 8-start)
            key = f'{s["problem_id"]}/{s["attempt"]}/{i}/{phase}/{start}'
            seed = int(digest("probe-v1/"+key)[:15], 16)
            file = self.directory / f"{phase}-{i:03}-{start}.json"
            if file.exists():
                batch = json.loads(file.read_text())
                if batch["seed"] != seed or batch["prefix_sha"] != digest(prefix) or batch["limit"] != limit:
                    raise ValueError("Probe mismatch")
            else:
                draws = self.prover.batch([(s["statement"], prefix)]*size, limit, .7, seed)
                batch = dict(seed=seed, limit=limit, prefix_sha=digest(prefix), draws=draws)
                save(file, batch)
            if len(batch["draws"]) != size:
                raise ValueError("Incomplete probe batch")
            if "checks" not in batch:
                batch["checks"] = [evaluate(self.pool, s["statement"], d, prefix)
                                   for d in batch["draws"]]
                save(file, batch)
            outcomes.update(o["status"] for o in batch["checks"])
        print(self.directory.name, phase, i, dict(outcomes), flush=True)
        # Don't infer a negative boundary solely from truncation/invalid responses.
        if outcomes["resource_failure"] or not (outcomes["solved"] or outcomes["failed"]):
            return None
        return outcomes["solved"]
