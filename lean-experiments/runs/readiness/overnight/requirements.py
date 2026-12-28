"""Sufficient and conditional sample requirements. Distribution-free power over a score class."""
from theory import *
from data import save
from scipy.optimize import brentq
def overflow(n,budget,mix,trig):
    # 2.5 n + mixed + 16 triggers. Conditional on f triggers, other draws are mixed
    # with probability (mix - trig) / (1 - trig).
    f=np.arange(n+1)
    return binom.pmf(f,n,trig)@binom.sf(np.floor(budget-2.5*n-17*f),n-f,(mix-trig)/(1-trig))
def sufficient(n,mix=.12,trig=.05):
    a,b=20,9;c=cutoff(n,a,b)
    l=int(2.5*n);h=20*n
    while h>l+1:
        j=(h+l)//2
        if overflow(n,j,mix,trig)<.01:h=j
        else:l=j
    spill=overflow(n,h,mix,trig)
    def floor(m):return min(tri_curve(n,a,b,c,p=m))-spill
    out=dict(n=n,cap=h,max_mixed=mix,max_trigger=trig,overflow=spill,
             size_upper=max(tri_curve(n,a,b,c)),
             max_proxy_80_pp=50*brentq(lambda m:floor(m)-.8,.001,.04))
    for i in [1.,1.125,1.25,1.375,1.5]:
        out['floor_at_'+str(i)]=max(floor(i/50),0)
    return out
if __name__=='__main__':
    rows=[]
    for n in [480,600,720,840,960,1200,1440,1680,1920,2160,2400,2880]:
        row=sufficient(n)
        print(n,row['cap'],*[round(v,4) for v in list(row.values())[6:]],flush=True)
        rows.append(row)
    save('requirements.csv',rows)
    print('actual cap stress',overflow(1680,6800,.12,.05))
