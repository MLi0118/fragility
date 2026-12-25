"""Paired replays. Always resample entire problems, never individual draws."""
from collections import Counter
import csv
from itertools import permutations
from statistics import mean

import numpy as np

from collect_attempts import pin, save, signature
from dataset import digest
from hierarchy import read
from phase3_analysis import predict
from phase3b import BASE, K, LIMIT, preferred

FIXED = ("restart","primary","continue","top","nested","compiler","hindsight","menu_oracle")
MODES = ("full","cache","ceiling")


def solved(x):
    return int(x["status"]=="solved")


def score(x, mode):
    if mode=="ceiling":
        return int(x["capped_status"]=="solved"), x["prompt"]+x["capped_tokens"]
    return solved(x), x["prompt"]+x["generated"]-(x["shared"] if mode=="cache" else 0)


def model_choices(data):
    # Frozen Phase 3A feature model fitted within this development cohort.
    # No target theorem outcomes or held-out draws enter fitting.
    records = []
    for r in data:
        pid = r["problem_id"]
        for m, draws in r["actions"].items():
            records.append(dict(problem_id=pid,key=pid+"/"+m,fold=int(digest("3b-router/"+pid),16)%5,
                base=r["initial"]["prompt"],old_length=r["initial"]["generated"],
                prompt_tokens=draws[0]["prompt"],initial_status=r["initial"]["status"],
                family=m,depth=int(m=="nested"),
                samples=[dict(status=d["status"],generated_tokens=d["generated"]) for d in draws[:2]]))
    predictions = predict(records)
    choices = {}
    for r in data:
        pid = r["problem_id"]
        def utility(m):
            pred = predictions[pid+"/"+m]
            return pred["prob"]/(r["actions"][m][0]["prompt"]+min(LIMIT,pred["length"]))
        if r["actions"]:
            choices[pid] = max(r["actions"],key=utility)
    return choices,predictions


def select(r):
    # Maximum empirical success with restart-first ties. Diagnostic only.
    methods = r["actions"]
    return max(["restart"]+sorted(set(methods)-{"restart"}),
               key=lambda m:sum(map(solved,methods[m][:2])))


def choose(r, policy, i, mode, model):
    actions = r["actions"]
    if policy=="primary":
        return r["preferred"]
    if policy=="compiler":
        return next(m for m in ("nested","top","restart") if m in actions)
    if policy=="router":
        return model[r["problem_id"]]
    if policy=="selected":
        return select(r)
    if policy in ("hindsight","menu_oracle"):
        menu = actions if policy=="menu_oracle" else ["restart",r["preferred"]]
        wins = [m for m in menu if score(actions[m][i],mode)[0]]
        return min(wins,key=lambda m:score(actions[m][i],mode)[1]) if wins else "restart"
    return policy if policy in actions else "restart"


def episode(r, i, policy, mode="full", model=None, delay=False, order=None):
    ok,cost = score(r["initial"],"full")
    if ok:
        return ok,cost
    if delay:
        ok,extra = score(r["delay"],mode)
        cost += extra
        if ok:
            return ok,cost
    m = choose(r,policy,i,mode,model)
    trial = r["actions"][m][i]
    steps = [trial]
    if order:
        # Fallback uses a second independent restart; policies coincide there.
        other = r["actions"]["restart"][i] if m!="restart" else r["delay"]
        steps = [trial,other] if order=="first" or m=="restart" else [other,trial]
    for d in steps:
        ok,extra = score(d,mode)
        cost += extra
        if ok:
            break
    return ok,cost


def bootstrap(n):
    rng = np.random.default_rng(31003)
    return rng.multinomial(n,np.full(n,1/n),size=10000).astype(float)


def ci(z):
    z = z[np.isfinite(z)]
    return list(map(float,np.percentile(z,[2.5,97.5]))) if z.size else [None,None]


def paired(a,b,w):
    """Columns are counts of successes and tokens summed across repeats per theorem."""
    aw,bw = w@a,w@b
    n, k = len(a), int(a[0,2])
    x,y = a.sum(0),b.sum(0)
    with np.errstate(divide="ignore",invalid="ignore"):
        s = 1-(aw[:,1]*bw[:,0])/(bw[:,1]*aw[:,0])
        savings = 1-x[1]*y[0]/(y[1]*x[0]) if x[0] and y[0] else None
    return dict(n=n,replays=k,solves=int(x[0]),baseline=int(y[0]),rate=float(x[0]/(n*k)),
                delta_pp=float(100*(x[0]-y[0])/(n*k)),ci_pp=ci(100*(aw[:,0]-bw[:,0])/(n*k)),
                tokens=int(x[1]),per_solve=float(x[1]/x[0]) if x[0] else None,
                savings=float(savings) if savings is not None else None,savings_ci=ci(s),
                improved=int(sum(a[:,0]>b[:,0])),hurt=int(sum(a[:,0]<b[:,0])))


def matrix(data,policy,mode="full",indices=range(K),**opts):
    return np.array([[*map(sum,zip(*(episode(r,i,policy,mode,**opts) for i in indices))),
                      len(indices)] for r in data],dtype=float)


def gap(r):
    a = r["actions"]
    if not a:
        return [0]*K
    return [solved(p)-solved(q) for p,q in zip(a[r["preferred"]],a["restart"],strict=True)]


def diag(data):
    eligible = [r for r in data if r["preferred"] not in (None,"restart")]
    rows = []
    for r in eligible:
        a = r["actions"]
        restart = list(map(solved,a["restart"]))
        preserve = list(map(solved,a[r["preferred"]]))
        d = gap(r)
        # Distinct indices remove the Bernoulli noise term in the estimated squared gap.
        pairs = list(permutations(range(K),2))
        rows.append(dict(problem_id=r["problem_id"],method=r["preferred"],
            restart=sum(restart),preserve=sum(preserve),diff=sum(d),delay=solved(r["delay"]),
            dev=sum(d[:2]),score=sum(d[2:]),
            squared_gap=mean(d[i]*d[j] for i,j in pairs),
            preserve_only=mean(preserve[i]*(1-restart[j]) for i,j in pairs),
            restart_only=mean(restart[i]*(1-restart[j]) for i,j in pairs)))
    if not rows:
        return {},rows
    w = bootstrap(len(rows))
    out = {}
    for col in ("squared_gap","preserve_only","restart_only","incremental"):
        z = np.array([r[col] if col!="incremental" else r["preserve_only"]-r["restart_only"]
                      for r in rows])
        out[col] = dict(mean=float(z.mean()),ci=ci(w@z/len(rows)))
    for label,part in [("all",rows),("early_positive",[r for r in rows if r["dev"]>0]),
                      ("early_negative",[r for r in rows if r["dev"]<0])]:
        out[label] = dict(n=len(part),heldout_positive=sum(r["score"]>0 for r in part),
            heldout_negative=sum(r["score"]<0 for r in part),
            heldout_delta_pp=50*mean(r["score"] for r in part) if part else None)
    return out,rows


def analyze(data):
    weights = bootstrap(len(data))
    report = {}
    for mode in MODES:
        base = matrix(data,"restart",mode)
        report[mode] = {p:paired(matrix(data,p,mode),base,weights) for p in FIXED}
    other = matrix(data,"primary",delay=True)
    late = matrix(data,"restart",delay=True)
    report["delayed"] = paired(other,late,weights)
    d = (other[:,0]-late[:,0]-np.array([sum(gap(r)) for r in data]))*100/K
    report["late_minus_early_pp"] = dict(mean=float(d.mean()),ci=ci(weights@d/len(d)))
    for mode in ("full","cache"):
        a,b = [matrix(data,"primary",mode,order=o) for o in ("first","last")]
        if not np.array_equal(a[:,0],b[:,0]):
            raise ValueError("Order changed coverage")
        report["order_"+mode] = paired(a,b,weights)
    report["groups"] = {}
    for tag,subset in [
            ("unsolved",[r for r in data if r["actions"]]),
            ("survivor",[r for r in data if r["actions"] and not solved(r["delay"])]),
            ("eligible",[r for r in data if r["preferred"] not in (None,"restart")]),
            *[(m,[r for r in data if r["preferred"]==m]) for m in ("top","nested","continue")]]:
        if subset:
            report["groups"][tag] = paired(matrix(subset,"primary"),matrix(subset,"restart"),
                                            bootstrap(len(subset)))
    choices,preds = model_choices(data)
    report["router_choices"] = Counter(choices.values())
    report["diagnostic_choices"] = Counter(select(r) for r in data if r["actions"])
    report["heldout"] = {}
    for policy in ("restart","primary","router","selected","menu_oracle"):
        a = matrix(data,policy,indices=(2,3),model=choices)
        b = matrix(data,"restart",indices=(2,3))
        report["heldout"][policy] = paired(a,b,weights)
    report["diagnostics"],rows = diag(data)
    return report,rows,dict(choices=choices,predictions=preds)


def main():
    pin(BASE/"analysis.json",signature("phase3b_analysis.py","phase3_analysis.py"))
    data = read(BASE/"trials.json")
    report,rows,model = analyze(data)
    draws = [d for r in data for d in [r["initial"],r["delay"],
             *(d for group in r["actions"].values() for d in group)] if d]
    if len(draws)!=len({d["seed"] for d in draws}):
        raise ValueError("Duplicate seed")
    report.update(draws=len(draws),generated=sum(d["generated"] for d in draws),
                  prompts=sum(d["prompt"] for d in draws),seconds=sum(d["seconds"] for d in draws),
                  counts={m:Counter(d["status"] for d in draws if d["key"].split("/")[-2]==m)
                          for m in ("initial","delay","restart","continue","top","nested")})
    save(BASE/"results.json",report)
    save(BASE/"router.json",model)
    if rows:
        with (BASE/"differences.csv").open("w",newline="") as f:
            writer = csv.DictWriter(f,fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    print(report["full"]["primary"])


if __name__=="__main__":
    main()
