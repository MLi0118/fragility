"""Secondary comparison, not a replacement for the frozen tests. No ticket randomness."""
from protocol import *
from math import prod
import csv
def value(counts,theta):
    return sum(prod((1+r*(theta-x)/(1-theta))**k for x,k in counts.items())
           for r in [F(1,4),F(1,2),F(3,4),F(9,10)])/4
def test(tag,arm,x,scale,den,adjust=False):
    d=Counter(F(v,scale) for v in x)
    def e(bp):
        u=F(bp,10000)
        if tag=='sd':u=(u*242-F(317908,10**6))/240
        if arm=='mid':u*=2
        return value(d,u)
    a=0;b=1000
    while b-a>1:
        m=(a+b)//2
        if e(m)>=den:b=m
        else:a=m
    assert e(a)<den<=e(b)
    print(tag,arm,'alpha 1/'+str(den),float(e(200)),b/100,flush=True)
for tag in [*SET,'sd']:
    rows=list(csv.DictReader((D/(tag+'-results.csv')).open()))
    if tag=='sd':
        for t in [8,16]:test(tag,str(t),[int(r['y'+str(t)]) for r in rows],10**8,80 if t==8 else 40)
    else:
        for arm in ['mid','wide']:test(tag,arm,[int(r[arm]) for r in rows],T[arm]['scale'],denom(tag,arm))
