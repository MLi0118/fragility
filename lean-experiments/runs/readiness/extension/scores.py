"""Exact estimators, ticket and finite-sample calibration for the two estimands."""
from fractions import Fraction as F
from math import comb,gcd
from pathlib import Path
from functools import lru_cache
from independent import bound
import json,sys
D=Path(__file__).resolve().parent
O=D.parent/'overnight'
sys.path.append(str(O))
from theory import tri_curve
tab=json.loads((O/'table-8-all-0.18.json').read_text())
def binary(k,h):return F(tab['values'][k*21+h],tab['scale'])
def multi(k,h,l,t=8):
    m=t+1;M=2*t+4
    a,b,c=F(k,m),F(h,M),F(l,m)
    u=F(comb(h,3),comb(M,3))
    g=1-F(comb(M-h,4),comb(M,4))-c*F(comb(h,4),comb(M,4))
    numerator=max(F(0),a*b-u,b*(a-c))
    assert 0<=numerator<=a*g<=1
    return numerator/(a*g) if numerator else F(0)
S=10**9
def rounded(score,ticket):
    # Directed ceiling is conservative even for irrational ticket thresholds.
    assert 0<=ticket<S and 0<=score<=1
    return [0,9,20][int(ticket<2*S*score)+int(ticket+S<2*S*score)]
def critical(n,p,den=20):
    lo=-1;hi=20*n+1
    while hi-lo>1:
        k=(lo+hi)//2
        if max(tri_curve(n,20,9,k,float(p)))<=1/den:lo=k
        else:hi=k
    for k in [lo,hi]:
        if k<0:continue
        v,_=bound(n,k,p.numerator,p.denominator)
        assert (v*den<=1)==(k==lo)
    return lo
def upper(n,stat,scale,den=20):
    # Invert and round up to 0.01 percentage points, exact rational safeguard.
    lo=0;hi=5000//scale
    while hi-lo>1:
        k=(lo+hi)//2
        if max(tri_curve(n,20,9,stat,scale*k/1e4))<=1/den:hi=k
        else:lo=k
    p=F(scale*hi,10000)
    if p>=F(1,2):return 100.
    num,j=bound(n,stat,p.numerator,p.denominator)
    assert num*den<=1
    return hi/100
if __name__=='__main__':
    for t in [0,1,2,4,8,12,16]:
        s=[multi(k,h,l,t) for k in range(t+2) for h in range(2*t+5) for l in range(t+2)]
        print(t,len(s),min(s),max(s))
    for p in [F(1,25),F(1,50)]:
        print('boundary',p,critical(1680,p),critical(1680,p,80))
