"""Bracket the one-dimensional signed-test price using exact derivative signs."""
from signed import *
from decimal import Decimal, localcontext
from math import comb
from functools import lru_cache
@lru_cache(None)
def upper(n,m,t,scale,k):
    h=50*2**31
    start=scale*2**31
    # s/h is the correction sum, p=(start+s)/h.
    @lru_cache(None)
    def c(s):
        x=start+s;y=h-x
        term=y**n; value=term
        for j in range(1,k+1):
            term=term*x*(n-j+1)//(y*j)
            value+=term
        # Sign of the log derivative after clearing common denominators.
        return value, value*t*m*y >= (n-k)*term*(m*h+t*s)
    lo=0;hi=h-start-1
    if not c(0)[1]:hi=0
    elif c(hi)[1]:lo=hi;hi+=1
    else:
        while hi-lo>1:
            s=(hi+lo)//2
            if c(s)[1]:lo=s
            else:hi=s
    num=c(lo)[0]*(m*h+t*hi)**m
    den=h**n*(m*h)**m
    with localcontext() as ctx:
        ctx.prec=45
        return float((Decimal(num)/den).ln())
if __name__=='__main__':
    results=[]
    for i in range(10):
        for r in json.loads(Path(f'signed{i}.json').read_text()):
            n,*ns=r['ns'];t=r['tilt'];scale=2-r['kind']
            last=min(n,int(.13*n+55))
            approx=price(n,ns,t,scale,last)
            bound=np.array([upper(n,sum(ns),t,scale,k) for k in range(last+1)])
            difference=max(bound-approx)
            assert difference<1e-6
            results.append(dict(world=r['world'],B=r['B'],kind=r['kind'],kmax=last,max_difference=difference))
            print(i,r['kind'],last,difference,flush=True)
    save('price_check.csv',results)
