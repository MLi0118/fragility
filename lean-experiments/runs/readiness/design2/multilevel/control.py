"""Refine the counting comparator and give it the same randomization privilege."""
from engine import *
from train import jobs
only=np.array([1000],np.int32)
def ctrl(name,n,B,seed,r):
    a=trials(name,n,B,1,0,seed,r,cs=only)
    c=a[:,0]-a[:,-1]
    j=int(binom.ppf(.05,n,.04))
    f=(.05-binom.cdf(j-1,n,.04))/binom.pmf(j,n,.04)
    assert 0<=f<=1
    return (a[:,2]<=B*2)*((c<j)+f*(c==j))
def run(i):
    plan=json.loads(Path(f'plan{i}.json').read_text())
    name,B=jobs[i]
    seed=36198200+i*20000
    opts=[]
    n0=plan['n0']
    for n in sorted({n0+d for d in range(-64,65,8)}|{plan['n'],n0}|{x[1] for x in plan['queue_scan']}):
        if n>=70:
            a=ctrl(name,n,B,seed+n,5000)
            opts.append((a.mean(),n))
    n=max(opts)[1]
    # Independent tests on different seeds from all tuning runs.
    reps=30000
    v=ctrl(name,n,B,seed+7900,reps)
    w=evaluate(trials(name,plan['n'],B,plan['K'],plan['L'],seed+8150,reps),B,plan['rule'])
    se=np.sqrt((v.var()+w.var())/reps)
    return dict(name=name,B=B,n_count=n,count=v.mean(),n_multi=plan['n'],multi=w.mean(),gap=w.mean()-v.mean(),se=se,reps=reps)
if __name__=='__main__':
    w=int(sys.argv[1])
    save(f'control{w}.csv',[run(i) for i in range(len(jobs)) if i%3==w])
