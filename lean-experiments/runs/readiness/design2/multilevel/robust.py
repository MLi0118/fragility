"""One plan shared across the P/Q/R alternatives, using mixture-average utility."""
from engine import *
def run(B,seed):
    names=['P','Q','R']
    candidates=range(6,17) if B==1650 else range(12,29,2)
    train=[]
    def get(n,K,L,trials_per,s):
        return np.vstack([trials(name,n,B,K,L,s+100*i,trials_per) for i,name in enumerate(names)])
    for j in candidates:
        n=nmin(j)
        for K,L in [(1,0),(3,8),(4,16)]:
            t=seed+1000*j+K
            a=get(n,K,L,1700,t)
            rule,obj=lp(n,B,a)
            b=get(n,K,L,1800,t+100000)
            train.append(dict(B=B,n=n,j=j,K=K,L=L,multi=evaluate(b,B,rule).mean(),count=replay(b,B,j).mean()))
    save(f'robust-{B}.csv',train)
    v=max(train,key=lambda r:r['multi'])
    w=max((r for r in train if r['K']==1),key=lambda r:r['count'])
    K,L,n,n0,j0=v['K'],v['L'],v['n'],w['n'],w['j']
    a=get(n,K,L,15000,seed+171000)
    rule,obj=lp(n,B,a)
    plan=dict(name='joint',B=B,n=n,n0=n0,j0=j0,K=K,L=L,rule=rule)
    (D/f'plan_joint{B}.json').write_text(json.dumps(plan,indent=1))
    rows=[]
    for i,name in enumerate(names):
        for l,e in enumerate([0.,.00025,3/2200]):
            s=seed+180000+i*9+l*2
            reps=15000 if not e else 5000
            a=trials(name,n,B,K,L,s,reps,e)
            b=trials(name,n0,B,1,0,s+1,reps,e,cs=np.array([1000],np.int32))
            p=evaluate(a,B,rule)
            q=replay(b,B,j0)
            row=dict(name=name,B=B,n=n,K=K,L=L,n_count=n0,j0=j0,err=e,reps=reps,multilevel=p.mean(),count=q.mean(),se=np.sqrt((p.var()+q.var())/reps))
            rows.append(row)
    save(f'joint-{B}.csv',rows)
if __name__=='__main__':
    b=int(sys.argv[1]);run(b,7510098+200*b)
