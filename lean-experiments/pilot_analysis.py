"""Exploratory replay. Do not use probe histories as model features or test results."""
from collections import Counter
from statistics import mean, median

from audit_pilot import checked_path, load
from pilot_cpu import RUN
from collect_attempts import save


def replay(draws, budget, cached=False):
    """One fixed action, no lookahead, no success credit for partial generations."""
    cost = 0
    for k,(prefill,gen,ok) in enumerate(draws):
        charge = 0 if cached and k else prefill
        if cost + charge >= budget:
            break
        cost += charge
        if cost + gen > budget:
            cost = budget
            break
        cost += gen
        if ok:
            return True,cost
    return False,cost


def choice(paths, budget, cached):
    wins = [(cost,i) for i,path in enumerate(paths)
            for ok,cost in [replay(path,budget,cached)] if ok]
    return min(wins)[1] if wins else 0


def history(r):
    paths = []
    for i in range(len(r["steps"])):
        draws = []
        for k in range(8):
            file = RUN/f'primary/{r["key"]}/{i}/{k}.json'
            d = load(file)
            draws.append((d["prompt_tokens"],d["generated_tokens"],
                          load(checked_path(file))["status"]=="solved"))
        paths.append(draws)
    return paths


def outcomes(paths,budget,cached):
    # Split before choosing. Both sides have the same prompt and continuation limits.
    for side in (0,1):
        select = [p[side::2] for p in paths]
        score = [p[1-side::2] for p in paths]
        choices = {"restart":0,"hindsight":choice(score,budget,cached),
                   "split_draw":choice(select,budget,cached)}
        yield {name:(j,*replay(score[j],budget,cached)) for name,j in choices.items()}


def compare(histories,budget,cached):
    sims = [s for h in histories for s in outcomes(h,budget,cached)]
    rows = {}
    for name in ("restart","hindsight","split_draw"):
        wins = sum(s[name][1] for s in sims)
        cost = sum(s[name][2] for s in sims)
        rows[name] = dict(solved=wins, episodes=len(sims), branches=sum(s[name][0]>0 for s in sims),
                          spent=cost, cost_per_solve=cost/wins if wins else None)
    return rows


def report():
    records,labels = load(RUN/"attempts.json"),load(RUN/"labels.json")
    failed = [x for x in records if x["status"]=="failed"]
    if [r["key"] for r in failed] != [r["key"] for r in labels]:
        raise ValueError("Incomplete audit")
    histories = [history(r) for r in failed]
    ids = {r["problem_id"] for r in failed}
    probes = [load(f) for p in ("primary","fresh") for f in (RUN/p).glob("*/*/*/*.json")]
    report = load(RUN/"summary.json")
    report.update(failed_problems=len(ids),multistep_failures=sum(len(r["steps"])>=2 for r in failed),
        mapped=sum(r["macro_error_step"] is not None for r in failed),
        probe_tokens=sum(r["generated_tokens"] for r in probes),
        probe_prefill=sum(r["prompt_tokens"] for r in probes),
        probe_limit_hits=sum(not r["stopped"] for r in probes),
        initial_median_tokens=median(r["generated_tokens"] for r in records),
        initial_mean_tokens=mean(r["generated_tokens"] for r in records),
        initial_elapsed_to_last_output=max(r["completion_seconds"] for r in records))
    report["replay"] = {mode:{str(b):compare(histories,b,cached) for b in (512,1024,2048,4096)}
                        for mode,cached in (("full_prefill",False),("reuse_identical_prompt",True))}
    save(RUN/"analysis.json",report)
    return report


if __name__=="__main__":
    print(report())
