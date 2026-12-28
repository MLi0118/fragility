"""Additional simultaneous summary and independent conditional-expectation check."""
from protocol import *
from report import records
from calibrate import endpoint
from lower import grid
from math import comb,prod
import csv
from functools import lru_cache
@lru_cache(None)
def independent(t,k,h,l,wide,g):
    # Held-out success difference by conditional sampling without replacement.
    m,M=t+1,2*t+4
    if k*h==0:return F(0)
    gate=F(k,m)*(1-F(comb(M-h,4),comb(M,4))-F(l,m)*F(comb(h,4),comb(M,4)))
    if not gate:return F(0)
    ans=F(0)
    for a,b,c in itertools.product(range(2),range(3),range(2)):
        pr=F(h,M)*F(k if a else m-k,m)*F(l if c else m-l,m)*F(comb(h-1,b)*comb(M-h,2-b),comb(M-1,2))
        if not pr:continue
        r=F(k-a,t)
        mid=F(comb(h-1-b,2),comb(M-3,2))
        early=F(l-c,t) if wide else F(2)
        if r>min(early,mid)+g:ans+=pr*(a-(c if early<mid else int(b==2)))
    return ans/gate
def bound(scores,down,den,reduce=False):
    def cap(bp):
        u=F(bp,10000)*(F(242,240) if reduce else 1)
        y=0
        for d,c in zip(scores,down):
            for r in [F(1,4),F(1,2),F(9,10)]:
                y+=prod((1+r*(x-u)/(c+u))**n for x,n in d.items())
        return y/9
    lo=-1;hi=10000
    while hi-lo>1:
        m=(lo+hi)//2
        if cap(m)>=den:lo=m
        else:hi=m
    return max(0,lo)/100
def main(tag):
    obs=read(D/(tag+'-results.json'));aux=read(D/(tag+'-lower.json'))
    rows=list(records(tag))[240 if tag=='dm' else 0:]
    for area,factor in [('mid',2),('wide',1)]:
        wide=area=='wide'
        scores=[];down=[]
        for g in [F(0),F(1,8),F(1,4)]:
            y=grid(wide,g)
            assert all(v==independent(8,*c,wide,g) for c,v in y.items())
            d=Counter()
            for state,b,e,tape in rows:
                # Ambiguous ordered screens may turn off the trigger.
                s,l,m=state
                vals=[y[k,h,r] for _,k,h,r in attainable(*state,b,e,tape)]
                if b!=1 or 1 not in s or (0 not in s and e!=0) or not tape:vals.append(F(0))
                d[min(vals)]+=1
            scores.append(d);down.append(-min(y.values()))
        assert bound(scores,down,160)==aux[area]['lower_pp']
        low=bound(scores,down,320)
        high=endpoint(obs['n'],obs[area]['points'],factor,2*denom(tag,area))
        print(tag,area,low,high,flush=True)
if __name__=='__main__':
    for tag in SET:main(tag)
