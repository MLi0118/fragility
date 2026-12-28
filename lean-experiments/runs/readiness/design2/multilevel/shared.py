"""Tune one randomized counting plan for the same equal mixture as the shared LP."""
from control import *
out=[]
for B in [1650,3000]:
    d=json.loads(Path(f'plan_joint{B}.json').read_text())
    seed=90111000+B*30
    names=['P','Q','R']
    grid={int(r['n']) for r in csv.DictReader(open(f'robust-{B}.csv'))}
    grid.update(range(min(grid),max(grid)+1,12))
    scores=[(np.mean([ctrl(name,n,B,seed+n*4+k,3500).mean() for k,name in enumerate(names)]),n) for n in sorted(grid)]
    n=max(scores)[1]
    for k,name in enumerate(names):
        reps=30000
        a=ctrl(name,n,B,seed+19000+k,reps)
        b=evaluate(trials(name,d['n'],B,d['K'],d['L'],seed+20000+k,reps),B,d['rule'])
        out.append(dict(B=B,name=name,n_multi=d['n'],n_count=n,multi=b.mean(),count=a.mean(),gap=b.mean()-a.mean(),se=np.sqrt((a.var()+b.var())/reps),reps=reps))
        print(out[-1],flush=True)
save('shared.csv',out)
