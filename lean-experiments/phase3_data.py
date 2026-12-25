"""Produce grouped prefix-level observations. Never pool outcomes across sampling protocols."""
from collections import Counter
from math import sqrt
from itertools import groupby
from statistics import mean

from collect_attempts import save
from hierarchy import PILOT, RUN, read
from phase3_check import checked_file, materialize
from phase3a import ActionDecoder, plan, jobs
from dataset import digest


def interval(w,n):
    """Wilson interval for probability of a verified completion per draw."""
    z=1.959963984540054
    center=(w+z*z/2)/(n+z*z)
    radius=z*sqrt(w*(n-w)/n+z*z/4)/(n+z*z)
    return [max(0.,center-radius),min(1.,center+radius)]


def summarize(draws):
    n=len(draws)
    counts=Counter(d["status"] for d in draws)
    wins=counts["solved"]
    generated=sum(d["generated_tokens"] for d in draws)
    prefill=sum(d["prompt_tokens"] for d in draws)
    return dict(successes=wins,draws=n,rate=wins/n,wilson95=interval(wins,n),
                outcomes=counts,generated=generated,prefill=prefill,
                cap_hits=sum(not d["stopped"] for d in draws),
                verified_per_1k_tokens=1000*wins/(generated+prefill))


def compact(d,v):
    return dict(seed=d["seed"],prompt_sha=d["prompt_sha"],status=v["status"],
                stopped=d["stopped"],generated_tokens=d["generated_tokens"],prompt_tokens=d["prompt_tokens"])


def historic(rows):
    """Include all primary Phase 2B trials, never outcome-selected fresh confirmations."""
    result=[]
    for r in rows:
        if r["status"]!="failed":
            continue
        for i in range(len(r["steps"])):
            draws=[]
            for k in range(8):
                rel=f'primary/{r["key"]}/{i}/{k}.json'
                path=PILOT/rel
                raw=read(path)
                v=read(PILOT/"checks"/rel)
                if digest(path.read_text())!=v["source"]:
                    raise ValueError(rel)
                draws.append(compact(raw,v))
            result.append(dict(problem_id=r["problem_id"],fold=r["fold"],original=r["key"],
                method="restart" if i==0 else "top"+str(i),limit=raw["limit"],**summarize(draws)))
    return result


def overlap(a,b):
    return next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y), min(len(a),len(b)))


def assemble():
    decoder=ActionDecoder()
    rows,actions=plan(decoder)
    prior=historic(rows)
    save(RUN/"historical-prefixes.json",prior)
    by_key={r["key"]:r for r in rows}
    streams={}
    for r in rows:
        ids=decoder.ids(decoder.prompt(r["statement"]))
        if len(ids)!=r["prompt_tokens"] or digest(str(ids))!=r["prompt_sha"]:
            raise ValueError("Prompt changed")
        streams[r["key"]]=ids+r["token_ids"]
    records=[]
    seeds={read(p)["seed"] for s in ("initial","primary","fresh") for p in (PILOT/s).rglob("*.json")}
    for a in actions:
        r=by_key[a["original"]]
        prompt=decoder.ids(decoder.prompt(r["statement"],a["prefix"]))
        reused=overlap(streams[r["key"]],prompt)
        draws=[]
        for job in jobs(rows,[a]):
            materialize(decoder,job)
            path=job[-1]
            d=read(path)
            v=read(checked_file(path))
            if digest(path.read_text())!=v["source"] or d["seed"] in seeds or a["prompt_sha"]!=d["prompt_sha"]:
                raise ValueError(job[0])
            if v["status"]=="solved" and not (v["verification"]["ok"] and v["verification"]["audit"]):
                raise ValueError("Missing Lean audit")
            seeds.add(d["seed"])
            draws.append(compact(d,v))
        family="top" if a["method"].startswith("top") else a["method"]
        rec={k:v for k,v in a.items() if k!="prefix"}
        rec.update(family=family,old_length=r["generated_tokens"],initial_status=r["status"],
                   prompt_reused=reused,base=r["prompt_tokens"],limit=d["limit"],samples=draws,
                   **summarize(draws))
        records.append(rec)
    save(RUN/"prefixes.json",records)
    return rows,records


if __name__=="__main__":
    _,records=assemble()
    print(len(records),summarize([d for r in records for d in r["samples"]]))
