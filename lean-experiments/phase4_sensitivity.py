"""Independent recount, paired cutoff and prompt contrasts, and timeout checks."""
from collections import Counter
import csv
import itertools

import numpy as np
from collect_attempts import save, signature
from hierarchy import read
from phase4 import BASE,CPU,freeze,T,sha
from phase4_check import endpoints,read_check
from phase4_concise import Concise
from phase4_analysis import GRIDS,weights,ci


def outcomes(v,i,t,b,changed=frozenset()):
    def status(arm,cap):
        end = min(cap,v["length"][arm])
        verdict = v["checks"][arm,end]
        return verdict["status"]=="solved" or (v["pid"],arm,end) in changed
    first = status(i,t)
    live = not first and not v["checks"][i,min(t,v["length"][i])]["stopped"]
    keep = status(i,t+b)
    new = status(1-i,b)
    full = status(1-i,t+b)
    return [first,live,keep,first or new, first or (keep if live else new),
            first or new or (live and keep),live and keep,live and new,live and full]


def extract(cpu,rows):
    path = BASE/cpu.model
    a = read(path/"initial_audit.json")
    assert a["n"]==2*len(rows) and a["matched"]==read(path/"initial_checks.json")["solved"]
    assert sha(cpu.weights)==read(path/"initial.json")["sha"]
    records = []
    for r in rows:
        v = dict(pid=r["problem_id"],length=[],checks={},chars=[])
        for i,arm in enumerate("ab"):
            ids = cpu.validate(cpu.request(r,arm))
            v["length"].append(len(ids))
            v["chars"].append(len(cpu.tokenizer.decode(ids,skip_special_tokens=True)))
            for end in endpoints(ids,arm):
                v["checks"][i,end] = read_check(cpu,r,arm,end,ids[:end])
        records.append(v)
    return records


def compute(records,t,b,changed=frozenset()):
    return np.array([[outcomes(v,i,t,b,changed) for i in (0,1)] for v in records],float).mean(axis=1)


def describe(records,reference=None):
    w = weights(len(records))
    def stat(z):
        return dict(mean=float(z.mean()),ci=ci(w@z/len(z)))
    def vec(key):
        return np.array([np.mean(v[key]) for v in records])
    lengths = [j for v in records for j in v["length"]]
    res = dict(tokens=sum(lengths),mean_tokens=stat(vec("length")),median=float(np.median(lengths)),
               chars=stat(vec("chars")))
    if reference:
        res["length_change"]=stat(vec("length")-np.array([np.mean(v["length"]) for v in reference]))
    for t,b in GRIDS:
        x = compute(records,t,b)
        first,live,long,two,keep,upper,k,r,f = x.T
        delta = keep-two
        assert np.array_equal(delta,k-r)
        d = dict(sums=list(map(int,x.sum(0)*2)),gap=stat(delta*100),vs_long=stat((keep-long)*100),
                 over_full=stat((k-f)*100),extra_length=stat((f-r)*100),
                 best_fixed_headroom=stat((upper-(keep if keep.sum()>=two.sum() else two))*100))
        if b==t and b<768:
            y = compute(records,t,1536-t)
            d["gap_minus_longer_budget"]=stat((delta-(y[:,4]-y[:,3]))*100)
        if reference:
            y = compute(reference,t,b)
            d["prompt_gap_change"]=stat((delta-(y[:,4]-y[:,3]))*100)
        res[f"{t}+{b}"]=d
    unknown = [(v["pid"],i,end) for v in records for (i,end),check in v["checks"].items()
               if check["status"]=="worker_limit"]
    alternatives = []
    for flags in itertools.product([0,1],repeat=len(unknown)):
        changed = {k for k,f in zip(unknown,flags) if f}
        x = compute(records,768,768,changed)
        alternatives.append([100*(x[:,j]-x[:,3]).mean() for j in [4,5]])
    res["worker_limits"]=dict(n=len(unknown),ranges=np.array(alternatives).T.tolist())
    return res


def main():
    rows = freeze()
    output = dict(code=signature("phase4_sensitivity.py"))
    standard = None
    for cpu in (CPU("goedel"),CPU("deepseek"),Concise()):
        data = extract(cpu,rows)
        results = describe(data,standard if cpu.model=="concise" else None)
        if cpu.model=="goedel":
            standard = data
        if cpu.model!="concise":
            p = BASE/cpu.model
            main = read(p/"results.json")["combined"]
            for k,x in main.items():
                if k!="confirm":
                    assert [x[m]["solved"] for m in ("long","two","resume","upper")]==results[k]["sums"][2:6]
            audit = read(p/"extra_audit.json")
            assert audit["matched"]==read(p/"extra_checks.json")["solved"]
            assert audit["n"]==4*len(read(p/"repeats.json"))
        output[cpu.model]=results
        print(cpu.model,results["mean_tokens"],results.get("length_change"),results["median"],results["chars"])
        for k in ("256+256","768+768","256+1280"):
            print(k,results[k])
        print("timeout ranges",np.array(results["worker_limits"]["ranges"]).min(1),np.array(results["worker_limits"]["ranges"]).max(1))
    save(BASE/"sensitivity.json",output)


if __name__=="__main__":
    main()
