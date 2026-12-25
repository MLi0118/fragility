"""Endpoint verification on exact token prefixes. Fresh audits reuse no REPL state."""
import argparse
from collections import Counter
import time

from collect_attempts import save,pin,signature
from dataset import digest
from hierarchy import read
from parsing import evaluate
from phase4 import BASE,MODELS,CPU,T,CUTS,freeze,sha,extra_jobs
from verifier import Pool


def path_for(model,pid,arm,end,folder="verified"):
    return BASE/model/folder/pid/f"{arm}_{end}.json"


def endpoints(tokens,arm):
    return sorted({min(c,len(tokens)) for c in CUTS}) if arm in ("a","b") else [len(tokens)]


def materialize(cpu,ids):
    raw = cpu.tokenizer.decode(ids,skip_special_tokens=False)
    stopped = ids[-1] in cpu.eos
    if stopped:
        marker = cpu.tokenizer.id_to_token(ids[-1])
        if not raw.endswith(marker):
            raise ValueError("Terminal token mismatch")
        # Normalize just the protocol's EOS spelling for the shared parser.
        raw = raw[:-len(marker)]+"<|im_end|>"
    return dict(raw=raw,stopped=stopped)


def check(pool,cpu,r,ids):
    draw = materialize(cpu,ids)
    elapsed = 0.
    for timeout in (45,180):
        if pool.workers[0].process is None:
            pool.workers[0].run("theorem warm4 : True := by trivial",60,"warm4")
        start = time.perf_counter()
        try:
            class Timed:
                def check(self,statement,body):
                    return pool.check(statement,body,timeout)
            v = evaluate(Timed(),r["statement"],draw)
            break
        except RuntimeError as exc:
            if "timed out" not in str(exc):
                raise
            if timeout==180:
                v = dict(status="worker_limit",body=None,detail=str(exc))
        finally:
            elapsed += time.perf_counter()-start
    return dict(v,seconds=elapsed,timeout=timeout,stopped=draw["stopped"],
                raw_sha=digest(draw["raw"]),offset=r["statement"].count("\n")+1)


def read_check(cpu,r,arm,end,ids,folder="verified"):
    pid = r["problem_id"]
    v = read(path_for(cpu.model,pid,arm,end,folder))
    draw = materialize(cpu,ids)
    if (v["source"]!=digest(str((r["statement"],ids))) or v["raw_sha"]!=digest(draw["raw"])
        or v["stopped"]!=draw["stopped"] or (pid,arm,end)!=(v["pid"],v["arm"],v["end"])):
        raise ValueError("Endpoint changed")
    return v


def process(pool,cpu,r,job,audit):
    meta,_,path = job
    tokens = cpu.validate(job)
    pid,arm = meta["pid"],meta["arm"]
    prior = cpu.validate(cpu.request(r,"a"))[:T] if arm.startswith("keep") else []
    counts = Counter()
    for end in endpoints(tokens,arm):
        ids = prior+tokens[:end]
        target = path_for(cpu.model,pid,arm,end)
        if not target.exists() and not audit:
            save(target,dict(check(pool,cpu,r,ids),pid=pid,arm=arm,end=end,
                             source=digest(str((r["statement"],ids)))))
        v = read_check(cpu,r,arm,end,ids)
        counts[v["status"]]+=1
        if audit and v["status"]=="solved":
            again = check(pool,cpu,r,ids)
            if (again["status"]!="solved" or again["body"]!=v["body"] or
                again["verification"]["audit"]!=v["verification"]["audit"]):
                raise ValueError(target)
    return counts


def main():
    p = argparse.ArgumentParser()
    p.add_argument("model",choices=MODELS)
    p.add_argument("--extra",action="store_true")
    p.add_argument("--watch",action="store_true")
    p.add_argument("--audit",action="store_true")
    args = p.parse_args()
    rows = freeze()
    pin(BASE/"verifier.json",signature("phase4_check.py"))
    lookup = {r["problem_id"]:r for r in rows}
    cpu = CPU(args.model)
    pending = extra_jobs(cpu,rows) if args.extra else [cpu.request(r,a) for r in rows for a in ("a","b")]
    if args.audit:
        pending.reverse()
    counts = Counter()
    n = 0
    with Pool() as pool:
        while pending:
            ready = [j for j in pending if j[2].exists()]
            if not ready:
                if args.watch:
                    time.sleep(10)
                    continue
                raise ValueError("Incomplete run")
            for j in ready:
                counts.update(process(pool,cpu,lookup[j[0]["pid"]],j,args.audit))
                pending.remove(j)
                n+=1
                print(n,j[0]["pid"],dict(counts),flush=True)
    tag = "extra" if args.extra else "initial"
    pin(BASE/args.model/(tag+"_checks.json"),dict(counts))
    if args.audit:
        pin(BASE/args.model/(tag+"_audit.json"),dict(n=n,matched=counts["solved"]))


if __name__=="__main__":
    main()
