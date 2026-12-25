"""Post-hoc checks that reuse the stored trials, never independent replications."""
from collections import Counter
from itertools import combinations
from statistics import mean

from hierarchy import RUN,originals,read
from collect_attempts import save
from phase3_analysis import predict,replay,score


def compare(episodes,policy):
    rows=[(e["results"]["restart"],e["results"][policy]) for e in episodes]
    wins=sum(a["solved"] for a,b in rows)
    selected=sum(b["solved"] for a,b in rows)
    spent=sum(a["cost"] for a,b in rows)
    actual=sum(b["cost"] for a,b in rows)
    gains=[e["problem_id"] for e,(a,b) in zip(episodes,rows) if b["solved"]>a["solved"]]
    losses=[e["problem_id"] for e,(a,b) in zip(episodes,rows) if b["solved"]<a["solved"]]
    waste=sum(a["cost"]-b["cost"] for a,b in rows if not (a["solved"] or b["solved"]))
    return dict(baseline=wins,wins=selected,gains=gains,losses=losses,baseline_cost=spent,
                spent=actual,unsolved_savings=waste,
                relative_savings=1-actual*wins/(spent*selected) if selected and wins else None)


def clairvoyant(episodes,records,cached):
    # A looser bound. Even in a losing episode allow choosing the cheapest failure.
    index={r["key"]:r for r in records}
    cost=0
    for e in episodes:
        result=e["results"]["oracle"]
        cost+=result["cost"]
        if result["solved"]:
            continue
        a=index[result["choice"]]
        idx=e["replicate"]
        cost-=score(a["samples"][idx],a,cached)[1]
        cost+=min(score(r["samples"][idx],r,cached)[1] for r in records if r["problem_id"]==e["problem_id"])
    ref=compare(episodes,"oracle")
    return dict(cost=cost,solved=ref["wins"],savings=1-cost*ref["baseline"]/(ref["baseline_cost"]*ref["wins"]))


def main():
    data=read(RUN/"prefixes.json")
    rows=originals()
    result={}
    for cached in (False,True):
        mode="cached" if cached else "full"
        episodes=read(RUN/f"episodes_{mode}.json")
        result[mode]={k:compare(episodes,k) for k in episodes[0]["results"]}
        result[mode]["cheapest_failure_bound"]=clairvoyant(episodes,data,cached)
        early=read(RUN/f"early_{mode}.json")
        result["early_"+mode]={k:compare(early,k) for k in early[0]["results"]}
    partitions=[]
    for sel in combinations(range(4),2):
        order=list(sel)+[i for i in range(4) if i not in sel]
        records=[dict(a,samples=[a["samples"][i] for i in order]) for a in data]
        model=predict(records)
        part=dict(select=sel)
        for cached in (False,True):
            for early in (False,True):
                ep=replay(rows,records,model,cached,early)
                mode=("early_" if early else "")+("cached" if cached else "full")
                part[mode]={k:compare(ep,k) for k in ("selected","model","oracle")}
        partitions.append(part)
    result["partitions"]=partitions
    save(RUN/"sensitivity.json",result)
    for m in ("full","cached","early_full","early_cached"):
        print(m)
        for k in ("selected","model","oracle"):
            x=result[m][k]
            print(k,x,[p[m][k]["wins"]-p[m][k]["baseline"] for p in partitions])
        print(result[m].get("cheapest_failure_bound"))


if __name__=="__main__":
    main()
