"""Counterfactual replay with paired per-theorem inference."""
from collections import Counter
import csv
import numpy as np

from collect_attempts import pin, save, signature
from dataset import digest
from hierarchy import read
from phase3c_gpu import BASE, CUTS, MAX, Decoder
from phase3c_verify import load_streams, protocol, verified, stops
from phase3c_policy import choose, features, crossfit, fold

POLICIES = ("long","two","resume","adaptive","error","oracle","retry_eos")
REFS = ("long","two","resume")
COLUMNS = ("solved","tokens","generation","verification","total","checks","timeouts")


def boundary(decoder, d, cap, verdicts):
    end = min(cap,len(d["tokens"]))
    v = verdicts[end]
    raw = decoder.tokenizer.decode(d["tokens"][:end],skip_special_tokens=False)
    if digest(raw)!=v["raw_sha"]:
        raise ValueError("Wrong boundary")
    return dict(end=end,ok=int(v["status"]=="solved"),status=v["status"],
                seconds=v["seconds"],elapsed=d["times"][str(end)],stopped=v["stopped"])


def records(decoder,r,pair,source):
    pid = r["problem_id"]
    checks = [{},{}]
    for i,end in stops(pair):
        checks[i][end] = verified(pid,i,end,source)
    ds = pair["draws"]
    for t in CUTS:
        for i in range(2):
            d = ds[i]
            prefix = boundary(decoder,d,t,checks[i])
            long = boundary(decoder,d,MAX,checks[i])
            fresh = boundary(decoder,ds[1-i],MAX-t,checks[1-i])
            live = not prefix["ok"] and not prefix["stopped"]
            x = None
            if live:
                raw = decoder.tokenizer.decode(d["tokens"][:t],skip_special_tokens=False)
                x = features("  -- Plan:"+raw,d["nll"][:t],pair["prompt_tokens"],checks[i][t])
            yield dict(pid=pid,key=f"{pid}/{i}/{t}",arm=i,cut=t,group=fold(pid),
                       prefill=pair["prefill"],prefix=prefix,long=long,fresh=fresh,
                       live=live,features=x,first=prefix["ok"],keep=long["ok"],new=fresh["ok"])


def replay(a, policy, estimates):
    # An extra fixed control skips any intermediate Lean check on live prefixes.
    if policy=="retry_eos":
        policy = "two" if a["prefix"]["stopped"] else "long"
    action = choose(a,policy,estimates)
    initial = a["prefix"]
    checks = [initial]
    seconds = initial["elapsed"]
    tokens = initial["end"]
    if action in ("keep","long"):
        result = a["long"]
        checks = [result] if action=="long" else [initial,result]
        # The cumulative long timing already includes the first t tokens.
        seconds,tokens = result["elapsed"], result["end"]
    elif action=="new":
        result = a["fresh"]
        checks.append(result)
        seconds += result["elapsed"]
        tokens += result["end"]
    elif action=="stop":
        result = initial
    else:
        raise ValueError(action)
    if tokens>MAX or (action=="keep" and not a["live"]):
        raise ValueError("Budget or action violation")
    gen = a["prefill"]+seconds
    lean = sum(v["seconds"] for v in checks)
    return dict(solved=result["ok"],tokens=tokens,generation=gen,verification=lean,
                total=gen+lean,checks=len(checks),timeouts=sum(v["status"]=="worker_limit" for v in checks),
                action=action)


def matrix(episodes):
    return np.array([[e[k] for k in COLUMNS] for e in episodes],dtype=float).reshape(-1,2,len(COLUMNS)).sum(1)


def bootstrap(n):
    return np.random.default_rng(31004).multinomial(n,np.full(n,1/n),size=10000).astype(float)


def interval(values):
    return np.percentile(values,[2.5,97.5]).tolist()


def metrics(mat):
    count,tokens,gen,lean,total,checks,timeouts = map(float,mat.sum(0))
    return dict(solves=int(count),rate=count/(2*len(mat)),generation=gen,verification=lean,
                total=total,tokens=int(tokens),checks=int(checks),timeouts=int(timeouts),
                seconds_per_solve=total/count,gen_per_solve=gen/count,tokens_per_solve=tokens/count)


def compare(a,b,w):
    aa,bb = a.sum(0),b.sum(0)
    delta = a[:,0]-b[:,0]
    wa,wb = w@a,w@b
    out = dict(delta_pp=float(delta.mean()*50),ci_pp=interval((w@delta)*50/len(a)),
               better=int(sum(delta>0)),worse=int(sum(delta<0)),tied=int(sum(delta==0)))
    for k in ("total","generation","tokens"):
        j = COLUMNS.index(k)
        out[k+"_saving"] = float(1-aa[j]*bb[0]/(bb[j]*aa[0]))
        out[k+"_ci"] = interval(1-wa[:,j]*wb[:,0]/(wb[:,j]*wa[:,0]))
    return out


def summarize(rows):
    if len(rows)%2 or any(a["pid"]!=b["pid"] or [a["arm"],b["arm"]]!=[0,1]
                           for a,b in zip(rows[::2],rows[1::2])):
        raise ValueError("Grouping error")
    estimates,models = crossfit(rows)
    eps = {p:[replay(a,p,estimates) for a in rows] for p in POLICIES}
    matrices = {p:matrix(v) for p,v in eps.items()}
    w = bootstrap(len(rows)//2)
    report = {}
    for p,m in matrices.items():
        report[p] = dict(metrics(m),actions=Counter(e["action"] for e in eps[p]),
                         vs={b:compare(m,matrices[b],w) for b in REFS if b!=p})
    live = [a for a in rows if a["live"]]
    report["decisions"] = dict(n=len(live),problems=len(set(a["pid"] for a in live)),
        outcomes=Counter(f'{a["keep"]}{a["new"]}' for a in live),
        adaptive=Counter(f'{a["keep"]}{a["new"]}/'+choose(a,"adaptive",estimates) for a in live),
        first=sum(a["first"] for a in rows),
        failed_eos=sum(not a["first"] and not a["live"] for a in rows),
        rescued_eos=sum(a["new"] for a in rows if not a["live"] and not a["first"]))
    return report,dict(predictions=estimates,models=models),eps


def main():
    pin(BASE/"analysis.json",signature("phase3c_analysis.py"))
    cohort = protocol()
    decoder = Decoder()
    groups = {t:[] for t in CUTS}
    seeds = set()
    for r in cohort:
        pair,source = load_streams(decoder,r)
        seeds.update(d["seed"] for d in pair["draws"])
        for a in records(decoder,r,pair,source):
            groups[a["cut"]].append(a)
    if len(seeds)!=2*len(cohort):
        raise ValueError("Repeated seed")
    result,models = {},{}
    with (BASE/"episodes.csv").open("w",newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["problem_id","arm","checkpoint","fold","policy","action",*COLUMNS])
        for t,rows in groups.items():
            summary,model,eps = summarize(rows)
            result[str(t)] = summary
            models[str(t)] = model
            for p,episodes in eps.items():
                for a,e in zip(rows,episodes,strict=True):
                    writer.writerow([a["pid"],a["arm"],t,a["group"],p,e["action"],*(e[k] for k in COLUMNS)])
            print(t,[(p,summary[p]["solves"],round(summary[p]["seconds_per_solve"],2)) for p in POLICIES])
    save(BASE/"decisions.json",groups)
    save(BASE/"models.json",models)
    save(BASE/"results.json",result)


if __name__=="__main__":
    main()
