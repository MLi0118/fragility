"""Gate transcript multinomial + indexed tie runs. Independent of original CPU code."""
from independent import *
import numpy as np
from scipy.stats import binom
from collections import defaultdict
from math import sqrt

def categories(law,e):
    entries=defaultdict(float)
    for w,q,x,t in law:
        w,q,x=map(float,(w,q,x))
        for bits in product(range(2),repeat=4):
            z=w*x**sum(bits)*(1-x)**(4-sum(bits))*.5
            for coin in (0,1):
                l,test=gateword(bits,coin)
                c=1+l
                for k in range(1,l+1):
                    entries[1+k,'bad',0,0]+=z*e*(1-e)**(k-1)
                u=z*(1-e)**l
                if test:
                    entries[c+2,'bad',0,0]+=u*e
                    entries[c+2,'clean',0,0]+=u*(1-e)*(1-q)
                    entries[c+2,'flag',x,q]+=u*(1-e)*q
                else:entries[c,'clean',0,0]+=u
    hits=[k for k,v in entries.items() if v>0 and k[1]=='flag']
    keys=hits+[k for k,v in entries.items() if v>0 and k[1]!='flag']
    probs=np.array([entries[k] for k in keys])
    assert abs(probs.sum()-1)<1e-11
    return keys,probs/probs.sum(),len(hits)
def sim(law,n,j,B,depth,err,reps,seed):
    rng=np.random.default_rng(seed)
    keys,prob,h=categories(law,err)
    counts=rng.multinomial(n,prob,size=reps)
    cost=counts@np.array([k[0] for k in keys])
    need=n-j-counts@np.array([int(k[1]=='clean') for k in keys])
    # Generate the ordered triggered types given the count of provisional flags.
    nf=counts[:,:h].sum(1)
    L=nf.max()
    t=rng.choice(h,(reps,L),p=prob[:h]/prob[:h].sum())
    lead=np.where(np.arange(L)<nf[:,None],1,10000)
    age=np.zeros_like(lead)
    # While no lead changes, this queue keeps working on the same job.
    # Skip ties geometrically. All ties cost 3 or 4 half-units.
    x,q=np.array([k[2:] for k in keys[:h]]).T
    e=1-err
    tie3=(1-q)*(1-x)*e**2
    tie4=((1-q)*x*(1-x)+q*x*x)*e**3
    tie=tie3+tie4
    assert tie.max()<1
    short=np.divide(tie3,tie,out=np.zeros_like(tie3),where=tie>0)
    other=np.array([q*(1-x)*e**2,q*x*(1-x)*e**3,(1-q)*x*x*e**3,
                    np.full(h,err),np.full(h,e*err),e**2*x*err])
    assert np.allclose(tie+other.sum(0),1)
    cut=(other/(1-tie)).cumsum(0)[:-1]
    r=np.where((cost<=2*B)&(need>0))[0]
    while len(r):
        col=lead[r].argmin(1);ok=lead[r,col]<10000
        r,col=r[ok],col[ok]
        key=t[r,col]
        left=depth-age[r,col]
        hold=rng.geometric(1-tie[key])-1
        steps=np.minimum(hold,left)
        cost[r]+=4*steps-rng.binomial(steps,short[key])
        lead[r[hold>=left],col[hold>=left]]=10000
        take=hold<left
        idx,k,typ=r[take],col[take],key[take]
        case=(rng.random(len(idx))>cut[:,typ]).sum(0)
        cost[idx]+=np.array([3,4,4,2,3,4])[case]
        age[idx,k]+=1+hold[take]
        a=lead[idx,k]+np.array([1,1,-1,0,0,0])[case]
        need[idx]-=(a==0)
        lead[idx,k]=np.where((a==0)|(case>=3)|(age[idx,k]==depth),10000,a)
        r=r[(need[r]>0)&(cost[r]<=2*B)]
    return ((need<=0)&(cost<=2*B)).mean()
if __name__=='__main__':
    rows=[]
    for k,r in enumerate(read('holdout.csv')):
        name=r['name'];law=pop(name+'-0')
        n,j,b,dep=[int(r[key]) for key in ['n','j','B','depth']]
        err=float(r['err'])
        N=12000
        p=sim(law,n,j,b,dep,err,N,130179+k)
        prev=float(r['p']);se=sqrt(p*(1-p)/N+prev*(1-prev)/int(r['reps']))
        z=(p-prev)/se
        rows.append(dict(name=name,n=n,j=j,B=b,depth=dep,err=err,previous=prev,audited=p,reps=N,z=z,
                        theory_ceiling=binom.cdf(j,n,float(2*gain(law)))))
        print(name,n,err,prev,p,round(z,2),flush=True)
    save('replication.csv',rows)
