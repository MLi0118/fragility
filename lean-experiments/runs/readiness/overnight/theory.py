"""Closed-form gated positive part and exact trinomial calibration. No model imports."""
from fractions import Fraction as F
from math import comb
from functools import lru_cache
import numpy as np
from scipy.stats import binom

def C(n,k):return comb(n,k) if n>=k>=0 else 0
@lru_cache(None)
def coeff(t,k,h):
    m=t+1
    M=2*t+4
    y=F(h,M)
    cubic=F(C(h,3),C(M,3))
    mixed=1-F(C(h,4)+C(M-h,4),C(M,4))
    return 2*(F(k,m)*y-cubic),F(k,m)*mixed,F(2*k,m)*(y-cubic)
@lru_cache(None)
def score(t,k,h,mode='all'):
    signed,full,thin=coeff(t,k,h)
    den=full if mode=='all' else thin
    assert mode in ['all','thin'] and max(0,signed)<=den<=1
    return max(F(0),signed)/den if den else F(0)
@lru_cache(None)
def upper_walk(t,k,h):
    # ordered first return averaged over pairing and ordering
    return sum((F(C(t,b)*C(t-b,h-2*b)*2**(h-2*b),C(2*t,h))*
           max(F(0),1-F((t-k)*b,(k+1)*(t-b+1))) for b in range(max(0,h-t),h//2+1)),F(0))
@lru_cache(None)
def ordered_coeff(t,k,h):
    M=2*t+4
    return F(k,t+1)*sum(F(C(h,j)*C(M-h,4-j),C(M,4))*w*upper_walk(t,k-1,h-j)
                      for j,w in [(1,F(1,2)),(2,1),(3,1)] if 0<=h-j<=2*t) if k else F(0)
@lru_cache(None)
def lower_coeff(t,k,h):
    # 2 E[X0 (B1-X1 X2) 1{estimated remaining signed difference > 0} | totals]
    if t<1:return F(0)
    M=2*t+4
    z=F(0)
    for b in range(2):
        for a in range(3):
            if b>k or k-b>t or 1+a>h or h-1-a>M-3:continue
            ok=F(k-b,t)>F(C(h-a-1,2),C(M-3,2))
            if ok:
                z+=F(2*(b-(a==2))*C(t,k-b)*C(2,a)*C(M-3,h-a-1),C(t+1,k)*C(M,h))
    return z

def quant(s):
    """Probability of output 1, .5, 0 via independent adjacent rounding."""
    a=max(0,2*s-1);b=2*(s-a)
    return a,b,1-a-b
def tri_curve(n,a,b,cut,p=.04):
    # Null mean p. Given J=j marked mixture slots, H~Bin(j,2p), W~Bin(n-j,p).
    j=np.arange(n+1)[:,None]
    h=np.arange(min(cut//b,n)+1)[None,:]
    return (binom.pmf(h,j,2*p)*binom.cdf((cut-b*h)//a,n-j,p)).sum(1)
def exact(n,a,b,cut):
    # Common denominator 25^n. CDF of a W+b H, for all possible J.
    assert a>=b>0
    den=25**n
    kmax=cut//a
    dist=[1]+[0]*kmax
    tail=[]
    for count in range(n+1):
        last=0; row=[]
        for d in dist:
            last+=d; row.append(last)
        tail.append(row)
        dist=[24*d+(dist[k-1] if k else 0) for k,d in enumerate(dist)]
    half=[1]+[0]*(cut//b)
    nums=[]
    for j in range(n+1):
        row=tail[n-j]
        nums.append(sum(q*row[(cut-b*h)//a] for h,q in enumerate(half) if q))
        half=[23*q+(2*half[k-1] if k else 0) for k,q in enumerate(half)]
    return max(nums),den,nums.index(max(nums))
@lru_cache(None)
def cutoff(n,a,b):
    assert 0<b<=a
    k=int(binom.ppf(.05,n,.04))
    if a==b:return a*k-1
    hi=min(a*(k+1),b*(int(binom.ppf(.05,n,.08))+1))
    lo=max(0,hi-2*a)
    while lo and max(tri_curve(n,a,b,lo))>.05:lo=max(0,lo-3*a)
    while hi>lo+1:
        c=(hi+lo)//2
        if max(tri_curve(n,a,b,c))<=.05:lo=c
        else:hi=c
    return lo
def power(n,a,b,c,one,half):
    # Unconditional trinomial power under iid proposed law.
    h=np.arange(min(c//b,n)+1)
    return float(binom.pmf(h,n,half)@binom.cdf((c-b*h)//a,n-h,one/(1-half)))
