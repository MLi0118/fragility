"""Post-hoc finite-sample sensitivity, not independent runs or confidence intervals."""
from collections import Counter
from itertools import combinations
from statistics import mean

from audit_pilot import RUN, load
from collect_attempts import save
from pilot_analysis import history, choice, replay


def sensitivity(histories, budget):
    deltas, savings = [], []
    for train in combinations(range(8),4):
        wins = spent = base = 0
        for paths in histories:
            select = [[p[k] for k in train] for p in paths]
            score = [[d for k,d in enumerate(p) if k not in train] for p in paths]
            j = choice(select,budget,False)
            restart, c0 = replay(score[0],budget)
            branch, cj = replay(score[j],budget)
            wins += int(branch)-int(restart)
            base += c0
            spent += cj
        deltas.append(wins)
        savings.append(base-spent)
    return dict(solve_delta_counts=Counter(deltas),mean_token_savings=mean(savings),
                min_savings=min(savings),max_savings=max(savings))


if __name__=="__main__":
    records = load(RUN/"attempts.json")
    solved = {r["problem_id"] for r in records if r["status"]=="solved"}
    failed = [x for x in records if x["status"]=="failed"]
    histories = [history(r) for r in failed]
    stats = dict(restart_successes=sum(ok for h in histories for _,_,ok in h[0]),
                 repair_successes=sum(ok for h in histories for path in h[1:] for _,_,ok in path),
                 actionable_problems=sorted({x["problem_id"] for x in failed}-solved),
                 sensitivity={str(b):sensitivity(histories,b) for b in [512,1024,2048,4096]})
    seeds = [load(p)["seed"] for s in ("primary","fresh","initial") for p in (RUN/s).rglob("*.json")]
    assert len(seeds) == len(set(seeds)) == 60+sum(len(h)*8 for h in histories)+load(RUN/"summary.json")["fresh"]
    save(RUN/"sensitivity.json",stats)
    print(stats)
