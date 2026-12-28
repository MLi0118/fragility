"""Implementation-sized depth caps and residual verifier risk."""
from experiment import *
def run(label,jlist,Bs,depth,seed):
    opts=[plans(4,4000)[j] for j in jlist]
    z=load(label+'-0')
    rows=[]
    for i,e in enumerate([0,.00025,.0005,3/2200]):
        reps=8000
        trials=sample(z,4,opts,seed=seed+i,reps=reps,err=e,depth=depth)
        for (n,j),v in zip(opts,trials.transpose(1,0,2)):
            for b in Bs:
                p=np.mean(v[:,0]<=b)
                rows.append(dict(model=label,depth=depth,n=n,j=j,budget=b,err=e,reps=reps,pass_rate=p))
    save('operational-'+label+'.csv',rows)
    for i in [0,.00025,.0005,3/2200]:
        print(label,i,[(b,)+max((r['pass_rate'],r['n']) for r in rows if r['err']==i and r['budget']==b) for b in Bs])
if __name__=='__main__':
    run('goedel',[14,15,16,17,18,19,20,21,22,24,26],[1650,1850,2000,2300],32,916374)
    run('deepseek',[9,15,16,17,18,19,20,21,22,24,26,28,30],[1650,3000,3500,4000],128,923178)
