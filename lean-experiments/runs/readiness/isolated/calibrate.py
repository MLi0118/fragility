from math import comb
from functools import lru_cache
from fractions import Fraction as F
import numpy as np
from scipy.stats import binom
from scipy.optimize import brentq
def numeric(n,price,mean):
    if price<0:return 0.
    j=np.arange(n+1)[:,None]
    h=np.arange(min(price//9,n)+1)[None,:]
    return float((binom.pmf(h,j,2*mean)*binom.cdf((price-9*h)//20,n-j,mean)).sum(1).max())
def certified(n,price,p,ceil=True):
    # Nonnegative recurrences. One outward rounding per entry in fixed-point.
    assert p>0 and p<=F(1,2) and price>=0
    num,den=p.numerator,p.denominator
    unit=2**96
    def step(z,r):
        m=den-1 if ceil else 0
        return [((den-r)*a+(r*z[k-1] if k else 0)+m)//den for k,a in enumerate(z)]
    z=[unit]*(price//20+1)
    rows=[z]
    for _ in range(n):z=step(z,num);rows.append(z)
    u=[unit]+[0]*(price//9)
    best=0
    for i in range(n+1):
        line=rows[n-i]
        t=sum(a*line[(price-9*j)//20] for j,a in enumerate(u))
        best=max(best,t)
        u=step(u,2*num)
    return F(best,unit**2)
@lru_cache(None)
def critical(n,scale,den=160):
    mean=F(scale,50)
    hi=min(20*(int(binom.ppf(1/den,n,float(mean)))+1),9*(int(binom.ppf(1/den,n,float(2*mean)))+1))
    lo=max(0,hi-50)
    if numeric(n,lo,float(mean))>1/den:lo=0
    while hi-lo>1:
        k=(lo+hi)//2
        if numeric(n,k,float(mean))<=1/den:lo=k
        else:hi=k
    assert certified(n,lo,mean)*den<=1<certified(n,lo+1,mean,False)*den
    return lo
def endpoint(n,stat,scale,den):
    f=lambda p:numeric(n,stat,p)-1/den
    if f(.5)>0:return 100.
    high=brentq(f,1e-10,.5,xtol=1e-10)
    i=int(np.ceil(high*10000/scale))
    if i*scale>5000:return 100.
    assert certified(n,stat,F(i*scale,10000))*den<=1
    return i/100
if __name__=='__main__':
    for n in [1440,2400,3360,3840]:
        print(n,[(s,critical(n,s)) for s in [1,2]],flush=True)
