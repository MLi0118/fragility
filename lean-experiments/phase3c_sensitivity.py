"""Exploratory timing checks, controller refits and timeout sensitivity."""
import copy
from itertools import product
from statistics import mean

import numpy as np

from collect_attempts import save, signature
from hierarchy import read
from phase3c_analysis import (BASE, POLICIES, REFS, bootstrap, interval, compare, matrix,
                             metrics, replay, crossfit)


def refits(rows, count=2000):
    # Resample paired theorems, repeating both the fitting and the evaluation.
    # Each repeated theorem keeps its original fold, so cannot enter its own fit.
    live = [a for a in rows if a["live"]]
    n = len(rows)//2
    weights = bootstrap(n)[:count]
    x = np.array([a["features"] for a in live],float)
    y = np.array([a["keep"]-a["new"] for a in live],float)
    groups = np.array([a["group"] for a in live])
    idx = np.flatnonzero([a["live"] for a in rows])//2
    out = np.zeros((count,len(live)))
    for g in range(5):
        test = groups==g
        train = ~test
        for i,w in enumerate(weights):
            u = w[idx[train]]
            b = np.average(y[train],weights=u)
            center = np.average(x[train],axis=0,weights=u)
            scale = np.sqrt(np.average((x[train]-center)**2,axis=0,weights=u))
            scale[scale<1e-8] = 1
            z = (x[train]-center)/scale
            beta = np.linalg.solve((z.T*u)@z+25*np.eye(z.shape[1]),(z.T*u)@(y[train]-b))
            out[i,test] = ((x[test]-center)/scale)@beta+b
    mats = {p:matrix([replay(a,p,{}) for a in rows]) for p in REFS}
    delta = (weights[:,idx]*(out>0))@y
    solved = weights@mats["two"][:,0]+delta
    return {p:interval((solved-weights@m[:,0])*50/n) for p,m in mats.items()}


def change_timeouts(rows):
    keys = {(a["pid"],arm,a[k]["end"]) for a in rows for k,arm in (
        ("prefix",a["arm"]),("long",a["arm"]),("fresh",1-a["arm"]))
        if a[k]["status"]=="worker_limit"}
    # These cases ended generation naturally, so no missing live features.
    variants = []
    for flags in product((0,1),repeat=len(keys)):
        assign = dict(zip(sorted(keys),flags))
        data = copy.deepcopy(rows)
        for a in data:
            for k,arm in (("prefix",a["arm"]),("long",a["arm"]),("fresh",1-a["arm"])):
                if a[k]["status"]=="worker_limit":
                    assert a[k]["stopped"]
                    a[k]["ok"] = assign[a["pid"],arm,a[k]["end"]]
            a.update(first=a["prefix"]["ok"],keep=a["long"]["ok"],new=a["fresh"]["ok"])
        pred,_ = crossfit(data)
        scores = {p:sum(replay(a,p,pred)["solved"] for a in data) for p in (*REFS,"adaptive")}
        variants.append({p:100*(scores["adaptive"]-scores[p])/len(rows) for p in REFS})
    return dict(endpoints=sorted(keys),variants=len(variants),
                ranges_pp={p:[min(v[p] for v in variants),max(v[p] for v in variants)] for p in REFS})


def explore(rows):
    n = len(rows)//2
    w = bootstrap(n)
    pred,_ = crossfit(rows)
    es = {p:[replay(a,p,pred) for a in rows] for p in POLICIES}
    es["cheapest_oracle"] = [max((a,b),key=lambda x:(x["solved"],-x["total"]))
                             for a,b in zip(es["two"],es["resume"])]
    out = {}
    for p,eps in es.items():
        m = matrix(eps)
        deadline = {}
        for s in (30,60,90):
            y = np.array([int(e["solved"] and e["total"]<=s) for e in eps]).reshape(n,2).sum(1)
            ref = np.array([int(e["solved"] and e["total"]<=s) for e in es["two"]]).reshape(n,2).sum(1)
            deadline[str(s)] = dict(solved=int(y.sum()),rate=float(y.mean()/2),
                                    vs_two_ci_pp=interval((w@(y-ref))*50/n))
        out[p] = dict(metrics(m),deadlines=deadline,by_arm=[sum(e["solved"] for e in eps[i::2]) for i in (0,1)],
                      vs_two=compare(m,matrix(es["two"]),w))
    return out


def main():
    data = read(BASE/"decisions.json")
    audit = read(BASE/"audit.json")
    results = read(BASE/"results.json")
    if audit["counts"]!=read(BASE/"checks.json"):
        raise ValueError("Recheck totals disagree")
    for t,counts in audit["baseline"].items():
        if any(results[t][p]["solves"]!=k for p,k in counts.items()):
            raise ValueError("Independent baseline mismatch")
    out = {t:explore(rows) for t,rows in data.items()}
    out["refit_intervals_pp"] = refits(data["768"])
    out["timeouts"] = change_timeouts(data["768"])
    out["code"] = signature("phase3c_sensitivity.py")
    save(BASE/"sensitivity.json",out)
    print(out["refit_intervals_pp"],out["timeouts"])
    for p,d in out["768"].items():
        print(p,d["by_arm"],[d["deadlines"][s]["solved"] for s in ("30","60","90")],
              "%.2f"%(100*d["vs_two"]["total_saving"]))


if __name__=="__main__":
    main()
