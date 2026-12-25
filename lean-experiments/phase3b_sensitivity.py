"""Exploratory checks, separate from the locked main analysis."""
from collections import Counter
from itertools import combinations
from statistics import mean
import numpy as np

from collect_attempts import save, signature
from hierarchy import read
from phase3b_analysis import BASE, K, bootstrap, ci, gap, matrix, paired, score, solved


def summarize(data):
    N = len(data)
    eligible = [r for r in data if r["preferred"] not in (None,"restart")]
    stats = {}
    for method in ("continue","top","nested","primary"):
        rows = []
        for r in eligible:
            a = r["actions"]
            key = r["preferred"] if method=="primary" else method
            if key in a:
                x,y = [sum(map(solved,a[m])) for m in (key,"restart")]
                rows.append((r["problem_id"],x,y))
        stats[method] = dict(n=len(rows),successes=[sum(r[j] for r in rows) for j in (1,2)],
            distinct=[sum(r[j]>0 for r in rows) for j in (1,2)],
            only=[pid for pid,x,y in rows if x and not y],
            restart_only=[pid for pid,x,y in rows if y and not x])
    optimistic = {}
    for mode in ("full","cache"):
        totals = []
        for r in data:
            wins,cost = score(r["initial"],"full")
            w,c = K*wins,K*cost
            if not wins:
                for i in range(K):
                    # Maximize solves, then minimize cost even on unsuccessful cases.
                    ok,neg = max((s,-t) for s,t in (score(ds[i],mode) for ds in r["actions"].values()))
                    w+=ok
                    c-=neg
            totals.append([w,c,K])
        optimistic[mode] = paired(np.array(totals),matrix(data,"restart",mode),bootstrap(N))
    timings = []
    timeout = Counter()
    split = Counter()
    for r in eligible:
        a = r["actions"]
        p,rs = a[r["preferred"]],a["restart"]
        for kind,ds in (("preserve",p),("restart",rs),("delay",[r["delay"]])):
            timeout[kind] += sum(d["status"]=="worker_limit" for d in ds)
        # Rotate the independent delay role over all five restarts. No gate scores itself.
        five = list(map(solved,[r["delay"],*rs]))
        win = mean(map(solved,p))
        early = win-mean(five)
        late = mean((1-y)*(win-(sum(five)-y)/K) for y in five)
        timings.append([early,late,late-early])
    timings.extend([[0,0,0]]*(N-len(eligible)))
    timings = np.array(timings)*100
    rotated = [dict(mean=float(t.mean()),ci=ci(bootstrap(N)@t/N)) for t in timings.T]
    for dev in combinations(range(K),2):
        test = sorted(set(range(K))-set(dev))
        pos = [gap(r) for r in eligible if sum(gap(r)[i] for i in dev)>0]
        votes = [sum(d[i] for i in test) for d in pos]
        split[str(dev)] = dict(n=len(pos),positive=sum(v>0 for v in votes),
                               negative=sum(v<0 for v in votes),net=sum(votes))
    delta = sum(sum(gap(r)) for r in eligible)
    bounds = [(delta-timeout["restart"])*100/(N*K),(delta+timeout["preserve"])*100/(N*K)]
    return dict(breadth=stats,cheapest_even_on_failures=optimistic,worker_limits=timeout,
                primary_worker_extremes_pp=bounds,rotating_gate_early_late_change_pp=rotated,
                split_positive_transfer=dict(split),code=signature("phase3b_sensitivity.py"))


if __name__=="__main__":
    result = summarize(read(BASE/"trials.json"))
    save(BASE/"sensitivity.json",result)
    print(result)
