"""Reconstruct matched-budget decisions, grouping both orders by theorem."""
import argparse
from collections import Counter
import csv
import numpy as np
from scipy.stats import beta

from collect_attempts import pin,save,signature
from hierarchy import read
from phase3c_policy import features,estimate
from phase4 import BASE,CPU,MAX,T,MODELS,SEEDS,freeze,extra_jobs
from phase4_check import endpoints,read_check,materialize

GRIDS = [(768,768),(256,256),(512,512),(256,1280),(512,1024),(1024,512),(1280,256)]
POLICIES = ("long","two","resume","adaptive","error","upper","retry")


def observations(cpu,r,controller):
    samples,checks = {},{}
    for arm in SEEDS:
        if arm not in ("a","b") and not samples.get("eligible"):
            continue
        prior = samples["a"][:T] if arm.startswith("keep") else []
        tokens = cpu.validate(cpu.request(r,arm,prior))
        samples[arm] = tokens
        for end in endpoints(tokens,arm):
            checks[arm,end] = read_check(cpu,r,arm,end,prior+tokens[:end])
        if arm=="a":
            v = checks["a",min(T,len(tokens))]
            samples["eligible"] = not v["stopped"] and v["status"]!="solved"
    def trial(arm,cap):
        v = checks[arm,min(cap,len(samples[arm]))]
        return v,int(v["status"]=="solved"),v["end"]
    repeat = None
    if samples["eligible"]:
        repeat = dict(pid=r["problem_id"],split=r["split"],
            keep=[trial(k,MAX)[1] for k in ("a","keep1","keep2")],
            new=[trial(k,MAX if k!="b" else T)[1] for k in ("b","new1","new2")])
    result = []
    for t,budget in GRIDS:
        for a,b in (("a","b"),("b","a")):
            v,first,n0 = trial(a,t)
            _,keep,n1 = trial(a,t+budget)
            _,new,n2 = trial(b,budget)
            _,full,_ = trial(b,t+budget)
            live = not v["stopped"] and not first
            early = False
            pred = None
            if live:
                raw = materialize(cpu,samples[a][:t])["raw"]
                length = len(cpu.ids(cpu.prompt(r["statement"])))
                # CPU produces no token scores. The controller consumes the
                # first twelve features only. No values from later tokens.
                x = features("  -- Plan:"+raw,[0.],length,v)[:12]
                early = bool(x[0])
                pred = estimate(controller,x)
            row = dict(pid=r["problem_id"],split=r["split"],arm=a,t=t,budget=budget,
                       live=int(live),early=int(early),score=pred,first=first,
                       first_status=v["status"],second=new,full_restart=full)
            for p in POLICIES:
                if p=="long" or (p=="retry" and not v["stopped"]):
                    ok,cost = keep,n1
                elif first:
                    ok,cost = 1,n0
                elif live and (p=="resume" or (p=="error" and not early) or
                    (p=="adaptive" and pred>0) or
                    (p=="upper" and (keep,-n1)>(new,-n0-n2))):
                    ok,cost = keep,n1
                else:
                    ok,cost = new,n0+n2
                if cost>t+budget:
                    raise ValueError("Budget exceeded")
                row[p],row[p+"_tokens"] = ok,cost
            result.append(row)
    return result,repeat


def weights(n):
    return np.random.default_rng(41004).multinomial(n,np.full(n,1/n),size=10000).astype(float)


def ci(x):
    return np.percentile(x,[2.5,97.5]).tolist()


def cp(k,n,alpha=.05):
    # One-sided exact upper endpoint for theorem-level occurrence.
    return float(beta.ppf(1-alpha,k+1,n-k)) if k<n else 1.


def summarize(rows):
    if len(rows)%2 or any(a["pid"]!=b["pid"] or [a["arm"],b["arm"]]!=["a","b"]
                          for a,b in zip(rows[::2],rows[1::2])):
        raise ValueError("Unpaired observations")
    n = len(rows)//2
    w = weights(n)
    def vec(key):
        return np.array([a[key] for a in rows]).reshape(n,2).sum(1)
    base = vec("two")
    costs = vec("two_tokens")
    results = {}
    for p in POLICIES:
        y,c = vec(p),vec(p+"_tokens")
        d = y-base
        with np.errstate(divide="ignore",invalid="ignore"):
            savings = 1-(w@c)*(w@base)/((w@y)*(w@costs))
        results[p] = dict(solved=int(sum(y)),rate=float(y.mean()/2),
            token_per_solve=float(sum(c)/sum(y)) if sum(y) else None,
            change_pp=float(d.mean()*50),ci_pp=ci(w@d*50/n),
            better=int(sum(d>0)),worse=int(sum(d<0)),
            saving=float(1-sum(c)*sum(base)/(sum(y)*sum(costs))) if sum(y) else None,
            saving_ci=ci(savings[np.isfinite(savings)]) if np.isfinite(savings).any() else None)
    live = [a for a in rows if a["live"]]
    def rates(subset):
        return dict(n=len(subset),keep=sum(a["long"] for a in subset),
            restart=sum(a["second"] for a in subset),full_restart=sum(a["full_restart"] for a in subset),
            adaptive=sum(a["adaptive"] for a in subset),
            outcomes=Counter(f'{a["long"]}{a["second"]}' for a in subset))
    k = results["upper"]["better"]
    # P(any exclusive success in either order) bounds mean gain per replay.
    results["mechanism"] = dict(n=n,first=int(sum(vec("first"))),
        retry_solved=sum(a["second"] for a in rows if not a["live"] and not a["first"]),
        eos_unsolved=sum(not a["live"] and not a["first"] for a in rows),
        live=rates(live),early=rates([a for a in live if a["early"]]),
        other=rates([a for a in live if not a["early"]]),
        adaptive_keeps=sum(a["score"]>0 for a in live),upper_any95=cp(k,n),upper_any_family95=cp(k,n,.05/4))
    return results


def confirm(repeats):
    result = {}
    for group in ("all","10","01","11","00"):
        sub = [r for r in repeats if group=="all" or f'{r["keep"][0]}{r["new"][0]}'==group]
        if not sub:
            result[group] = dict(n=0)
            continue
        y = np.array([[sum(r[m][1:]) for m in ("keep","new")] for r in sub])
        d = (y[:,0]-y[:,1])/2
        result[group] = dict(n=len(sub),keep=int(y[:,0].sum()),restart=int(y[:,1].sum()),
            positive=int(sum(d>0)),negative=int(sum(d<0)),delta_pp=float(100*d.mean()),
            ci_pp=ci(weights(len(sub))@d*100/len(sub)))
    return result


def analyze(model):
    rows = freeze()
    cpu = CPU(model)
    root = BASE/model
    controller = read(BASE/"protocol.json")["controller"]
    jobs = [cpu.request(r,k) for r in rows for k in ("a","b")]+extra_jobs(cpu,rows)
    if set(j[2] for j in jobs)!=set((root/"raw").rglob("*.json")):
        raise ValueError("Missing or extra records")
    if [j[0] for j in jobs]!=read(root/"initial.json")["manifest"]+read(root/"extra.json")["manifest"]:
        raise ValueError("Wrong schedule")
    if read(root/"initial.json")["sha"]!=read(root/"extra.json")["sha"]:
        raise ValueError("Model changed")
    episodes,repeat = [],[]
    for r in rows:
        rec,rep = observations(cpu,r,controller)
        episodes.extend(rec)
        if rep:
            repeat.append(rep)
    with (root/"episodes.csv").open("w",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(episodes[0]))
        writer.writeheader()
        writer.writerows(episodes)
    save(root/"repeats.json",repeat)
    out = {}
    for split in ("workbook","valid","combined"):
        chosen = [a for a in episodes if a["split"]==split or split=="combined"]
        out[split] = {f"{t}+{b}":summarize([a for a in chosen if a["t"]==t and a["budget"]==b])
                      for t,b in GRIDS}
        out[split]["confirm"] = confirm([a for a in repeat if a["split"]==split or split=="combined"])
        x = out[split]["768+768"]
        print(model,split,[x[p]["solved"] for p in POLICIES],x["mechanism"]["live"])
    save(root/"results.json",out)


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("model",nargs="*",default=list(MODELS))
    pin(BASE/"analysis.json",signature("phase4_analysis.py"))
    for model in p.parse_args().model:
        analyze(model)
