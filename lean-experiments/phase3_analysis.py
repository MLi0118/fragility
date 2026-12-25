"""Exploratory one-extra-draw replay on the entire Phase 2B validation cohort."""
from collections import Counter, defaultdict
from statistics import mean

import numpy as np
from scipy.special import expit
from scipy.optimize import minimize

from collect_attempts import save
from hierarchy import RUN,read
from phase3_data import assemble,summarize


def features(r):
    # Only features known before a new continuation is generated.
    kind=r["family"]
    start=kind=="restart"
    old=0 if start else r["old_length"]
    return [1.,r["base"]/512,old/1536,(r["prompt_tokens"]-r["base"])/max(old,1),
            (r["depth"] or 0)/5, float(not start and r["initial_status"]!="failed"),
            *[float(kind==k) for k in ("continue","top","nested","backoff")]]


def fit_predict(train,test):
    if {r["problem_id"] for r in train}&{r["problem_id"] for r in test}:
        raise ValueError("Problem leakage")
    x=np.array([features(r) for r in train])
    z=np.array([features(r) for r in test])
    wins=np.array([sum(d["status"]=="solved" for d in r["samples"][:2]) for r in train])
    # Binomial logistic baseline, fixed L2 penalty with weak shrinkage on intercept.
    weight=np.array([.1]+[1.]*(x.shape[1]-1))
    def obj(w):
        a=x@w
        return ((2*np.logaddexp(0,a)-wins*a).sum()+.5*(weight*w*w).sum(),
                x.T@(2*expit(a)-wins)+weight*w)
    sol=minimize(obj,np.zeros(x.shape[1]),jac=True,method="L-BFGS-B")
    if not sol.success:
        raise RuntimeError(sol.message)
    lengths=np.array([mean(d["generated_tokens"] for d in r["samples"][:2]) for r in train])
    beta=np.linalg.solve(x.T@x+np.diag(weight),x.T@lengths)
    return expit(z@sol.x),np.clip(z@beta,1,1024),(wins.sum()+.5)/(2*len(wins)+1)


def predict(records):
    predictions={}
    for fold in sorted({r["fold"] for r in records}):
        train=[r for r in records if r["fold"]!=fold]
        test=[r for r in records if r["fold"]==fold]
        probs,costs,base=fit_predict(train,test)
        for r,p,c in zip(test,probs,costs):
            predictions[r["key"]]=dict(prob=float(p),length=float(c),constant=float(base))
    return predictions


def score(draw,action,cached):
    prefill=draw["prompt_tokens"]-(action["prompt_reused"] if cached else 0)
    return int(draw["status"]=="solved"),prefill+draw["generated_tokens"]


def menu_choice(menu,model,cached):
    # Choose before accessing the two held-out draws.
    def utility(r):
        x=model[r["key"]]
        return x["prob"]/(r["prompt_tokens"]-(r["prompt_reused"] if cached else 0)+x["length"])
    def select(options):
        def key(r):
            wins,cost=map(sum,zip(*(score(d,r,cached) for d in r["samples"][:2])))
            return wins/cost
        return max(options,key=key)  # Restart first for all-zero ties.
    starters=[r for r in menu if r["family"]=="restart"]
    if len(starters)!=1:
        raise ValueError("Need exactly one restart per problem")
    ordered=starters+sorted([r for r in menu if r["family"]!="restart"],key=lambda r:r["key"])
    chosen={"restart":ordered[0],"model":max(ordered,key=utility),"selected":select(ordered)}
    for family in ("top","continue","nested"):
        chosen[family]=next((r for r in ordered if r["family"]==family),ordered[0])
    return chosen,ordered


def replay(rows,records,model,cached,early=False):
    by_id=defaultdict(list)
    actions=defaultdict(list)
    for r in rows:
        by_id[r["problem_id"]].append(r)
    for r in records:
        actions[r["problem_id"]].append(r)
    results=[]
    for pid,attempts in by_id.items():
        if len(attempts)!=2:
            raise ValueError("Unexpected initial batch size")
        if early:
            # Conditional, exploratory replay. No outcomes from the sibling may enter
            # the decision. Only include failed first attempts with fresh restart trials.
            first=attempts[0]
            actions[pid]=[a for a in actions[pid] if a["original"]==first["key"]]
            if first["status"]=="solved" or not actions[pid]:
                continue
            attempts=[first]
        spent=sum(r["generated_tokens"]+r["prompt_tokens"] for r in attempts)
        if cached and not early:
            spent-=attempts[0]["prompt_tokens"]
        initial=any(r["status"]=="solved" for r in attempts)
        choices,ordered=({},[]) if initial else menu_choice(actions[pid],model,cached)
        for idx in (2,3):
            result={}
            if not initial:
                for name,allowed in (("top_oracle",{"top","restart"}),
                                     ("with_nested_oracle",{"top","restart","nested","backoff"}),
                                     ("no_nested_oracle",{"top","restart","continue"}),
                                     ("oracle",{"top","restart","nested","backoff","continue"})):
                    possible=[r for r in ordered if r["family"] in allowed]
                    wins=[r for r in possible if r["samples"][idx]["status"]=="solved"]
                    choices[name]=min(wins,key=lambda r:score(r["samples"][idx],r,cached)[1]) if wins else ordered[0]
            for name in ("restart","top","continue","nested","selected","model","top_oracle","with_nested_oracle","no_nested_oracle","oracle"):
                if initial:
                    result[name]=dict(solved=1,cost=spent,choice="done")
                else:
                    a=choices[name]
                    ok,cost=score(a["samples"][idx],a,cached)
                    result[name]=dict(solved=ok,cost=spent+cost,choice=a["key"])
            results.append(dict(problem_id=pid,replicate=idx,initial=initial,results=result))
    return results


def summarize_replay(episodes):
    groups=defaultdict(list)
    for e in episodes:
        groups[e["problem_id"]].append(e)
    rng=np.random.default_rng(7353)
    # Paired resampling keeps both replays and both original attempts of each theorem together.
    ix=rng.integers(len(groups),size=(10000,len(groups)))
    def totals(name):
        return np.array([[sum(e["results"][name][k] for e in group)
                          for k in ("solved","cost")] for group in groups.values()])
    def ratio(x):
        return np.divide(x[...,1],x[...,0],out=np.full(x.shape[:-1],np.nan),where=x[...,0]>0)
    ref=totals("restart")
    refboot=ref[ix].sum(axis=1)
    out={}
    for name in episodes[0]["results"]:
        arr=totals(name)
        boot=arr[ix].sum(axis=1)
        wins,cost=arr.sum(axis=0)
        choices=Counter(e["results"][name]["choice"].split("/")[-1] for e in episodes if not e["initial"])
        out[name]=dict(solved=int(wins),episodes=len(episodes),solve_rate=float(wins/len(episodes)),
            cost_per_solve=float(cost/wins) if wins else None,choices=choices,
            solve_delta_ci=np.quantile((boot[:,0]-refboot[:,0])/len(episodes),[.025,.975]).tolist(),
            relative_savings=float(1-ratio(arr.sum(axis=0))/ratio(ref.sum(axis=0))),
            savings_ci=np.nanquantile(1-ratio(boot)/ratio(refboot),[.025,.975]).tolist())
    return out


def main():
    rows,records=assemble()
    pred=predict(records)
    save(RUN/"grouped_predictions.json",pred)
    report={}
    all_draws=[d for r in records for d in r["samples"]]
    report["total"]=summarize(all_draws)
    report["by_family"]={f:summarize([d for r in records if r["family"]==f for d in r["samples"]])
                         for f in sorted({r["family"] for r in records})}
    report["brier"]={key:mean((pred[r["key"]][key]-(d["status"]=="solved"))**2
                    for r in records for d in r["samples"][2:]) for key in ("prob","constant")}
    for mode in ("full","cached"):
        episodes=replay(rows,records,pred,mode=="cached")
        save(RUN/f"episodes_{mode}.json",episodes)
        report[mode]=summarize_replay(episodes)
        early=replay(rows,records,pred,mode=="cached",early=True)
        report["early_"+mode]=summarize_replay(early)
        save(RUN/f"early_{mode}.json",early)
    save(RUN/"results.json",report)
    print(report["total"],report["brier"])


if __name__=="__main__":
    main()
