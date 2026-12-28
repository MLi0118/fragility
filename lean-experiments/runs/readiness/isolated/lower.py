"""Auxiliary sign and magnitude test. Fixed after launch, before probes."""
from protocol import *
from report import records
from math import comb
from functools import lru_cache
import numpy as np
def witness(k,h,l,wide,gap):
    # h includes the origin and two held-out midpoint endings.
    num=0
    for f,r,e in itertools.product(range(2),range(3),range(2)):
        if not (0<=k-f<=8 and 0<=h-1-r<=17 and 0<=l-e<=8):continue
        multiplicity=comb(8,k-f)*comb(2,r)*comb(17,h-1-r)*comb(8,l-e)
        fresh=F(k-f,8)
        mid=F(comb(h-1-r,2),136)
        early=F(l-e,8)
        choose_early=wide and early<mid
        if fresh-(early if choose_early else mid)>gap:
            num+=multiplicity*(f-(e if choose_early else int(r==2)))
    gate=comb(8,k-1)*((comb(20,h)-comb(16,h))*comb(9,l)-(comb(16,h-4)*comb(8,l-1) if h>=4 and l else 0)) if k else 0
    if not gate:assert num==0
    return F(num,gate or 1)
strategies=[(w,g) for w in [False,True] for g in [F(0),F(1,8),F(1,4)]]
@lru_cache(None)
def grid(w,g):
    a={(k,h,l):witness(k,h,l,w,g) for k,h,l in np.ndindex(10,21,10)}
    assert -1<=min(a.values())<0<max(a.values())<=1
    return a
def evaluate(tag):
    skip=240 if tag=='dm' else 0
    import math
    results={}
    counts=[Counter() for _ in strategies]
    for i,(state,b,e,tape) in enumerate(records(tag)):
        if i<skip:continue
        cells=attainable(*state,b,e,tape)
        sure=bool(cells) and b==1 and state[0].count(1)>0 and (state[0].count(0)>0 or e==0)
        for j,params in enumerate(strategies):
            vals=[grid(*params)[k,h,l] for _,k,h,l in cells]
            counts[j][min(vals if sure else vals+[F(0)])]+=1
    n=sum(counts[0].values())
    for wide in [False,True]:
        bets=[];means=[]
        for j,(w,g) in enumerate(strategies):
            if w!=wide:continue
            downside=-min(grid(w,g).values())
            means.append(float(sum(k*v for k,v in counts[j].items())/n)*100)
            for risk in [F(1,4),F(1,2),F(9,10)]:
                bets.append((counts[j],downside,risk))
        # Increasing null boundary reduces the bettor's final capital.
        def capital(bp,exact):
            u=F(bp,10000)
            if exact:
                return sum(math.prod(((c+(1-r)*u+r*v)/(c+u))**t for v,t in d.items()) for d,c,r in bets)/len(bets)
            return sum(math.exp(sum(t*math.log(float((c+(1-r)*u+r*v)/(c+u))) for v,t in d.items())) for d,c,r in bets)/len(bets)
        lo=-1;hi=10000
        while hi>lo+1:
            k=(lo+hi)//2
            if capital(k,False)>=160:lo=k
            else:hi=k
        if lo>=0:assert capital(lo,True)>=160
        assert capital(hi,True)<160
        res=dict(n=n,min_risks=[float(-min(grid(w,g).values())) for w,g in strategies if w==wide],
                 means_pp=means,capital_zero=capital(0,False),positive=lo>=0,lower_pp=max(0,lo)/100)
        results['wide' if wide else 'mid']=res
        print(tag,wide,res,flush=True)
    save(D/(tag+'-lower.json'),results)
if __name__=='__main__':
    if 'lock' in sys.argv:
        assert not (D/'auxiliary.json').exists() and len(list((D/'dm').glob('raw-*')))<20
        assert not any(list((D/tag).glob('raw-*')) for tag in ['gw','dw','gm'])
        save(D/'auxiliary.json',dict(freeze=sha(D/'freeze.json'),code=sha(D/'lower.py'),note=sha(D/'AUXILIARY.md'),
                   raw=[sha(p) for p in sorted((D/'dm').glob('raw-*.json'))]))
    else:
        assert sha(D/'lower.py')==read(D/'auxiliary.json')['code']
        for tag in sys.argv[1:]:evaluate(tag)
