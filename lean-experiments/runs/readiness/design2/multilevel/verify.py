"""Integer/fraction verification independent of the LP and simulation."""
from math import comb
from fractions import Fraction as F
from pathlib import Path
from functools import lru_cache
import csv,json
D=Path(__file__).parent
fractions=[0,100,200,333,450,550,650,750,850,930,1000]
@lru_cache(None)
def good(s,m,c):
    # k of the s would clear in a complete audit. Probability of at
    # least c clears in a uniformly sampled prefix of size m.
    return [sum(comb(k,i)*comb(s-k,m-i) for i in range(c,min(k,m)+1)) for k in range(s+1)]
def check(plan):
    n=plan['n']; rule=plan['rule']; highest=max(map(int,rule))
    # Given J=j, multiply through by 25^n and decision denominator.
    den=25**n*10**8
    numer=[0]*(highest+1)
    for raw,actions in rule.items():
        s=int(raw)
        assert 0<=s<=n and sum(a[-1] for a in actions)<=1
        vals=[F(0)]*(s+1)
        for idx,m,c,p in actions:
            assert fractions[idx]*s//1000==m and 0<=c<=m<=s and p>=0
            assert (p*10**8).denominator==1
            h=good(s,m,c)
            v=p*10**8/comb(s,m)
            for k in range(c,s+1):vals[k]+=v*h[k]
        for j in range(s+1):
            inner=sum(comb(j,k)*24**k*vals[k] for k in range(j+1))
            numer[j]+=comb(n-j,s-j)*24**(n-s)*inner
    bound=max(numer)/den
    assert bound<=F(1,20)
    # For z=0 (J=0) the composite size is at least the first coefficient.
    n0=plan['n0'];j=plan['j0']
    count=F(sum(comb(n0,k)*24**(n0-k) for k in range(j+1)),25**n0)
    assert count<=F(1,20)
    from scipy.stats import binom
    import numpy as np
    z=np.arange(0,min(1,(highest+5)/n),1/(30*n))
    actual=binom.pmf(np.arange(highest+1),n,z[:,None])@np.array([float(v/den) for v in numer])
    return float(bound),max(actual),float(count)
if __name__=='__main__':
    for path in sorted(D.glob('plan*.json')):
        d=json.loads(path.read_text(),parse_float=F)
        print(path.name,d['name'],d['B'],*check(d),flush=True)
