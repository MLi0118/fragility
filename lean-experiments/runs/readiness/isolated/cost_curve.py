"""Matched replay depth and hard-budget comparison on follow-up. Descriptive plug-in only."""
from strata_report import *
from scores import multi
from controls import ticket_chance
from theory import power
from scipy.stats import binom
from math import ceil
from functools import lru_cache
@lru_cache(None)
def cut(n):
    k=int(binom.ppf(.025,n,float(p0)))
    a,b=0,20*(k+1)
    while b-a>1:
        j=(a+b)//2
        if numeric(n,j,float(p0))<=.025:a=j
        else:b=j
    return a
def main():
    data=list(rows());rng=np.random.default_rng(92508)
    results=[]
    for t in [0,1,2,4,6,8,10,12,14,16]:
        cost=np.array([2.5+('B' in g)+.75*('E' in g)+2.75*t*int(bool(v)) for s,g,v in data])
        for mode in (['closed','fitted'] if t in [8,16] else ['closed']):
            y=[]
            for s,g,v in data:
                cells=feasible(s,g,v,t)
                if mode=='closed':val=max((ceil(10**8*multi(k,h,l,t)) for k,h,l in cells),default=0)
                else:val=max((tab(t)['scores'][(k*(2*t+5)+h)*(t+2)+l] for k,h,l in cells),default=0)
                y.append(val/1e8)
            z=np.array(y)
            one=np.maximum(0,2*z-1).mean();half=2*(z.mean()-one)
            row=dict(method=mode,t=t,cost=cost.sum(),proxy_pp=(240*z.mean()+2*float(cap))*100/242,
                     ticket_pass=ticket_chance(z,cut(N)),power_at_n=power(N,20,9,cut(N),one,half))
            for B in [12000,20000,24000]:
                n=int(B/cost.mean())
                while n*cost.mean()+2.5*np.sqrt(n)*cost.std()>B:n-=1
                test=cut(n)
                # Resample joint cost and price counts exactly via the finite multinomial.
                freq=Counter()
                for c,u in zip(cost,z):
                    for price,mass in [(20,max(0,2*u-1)),(9,2*min(u,1-u)),(0,max(0,1-2*u))]:
                        if mass:freq[c,price]+=mass/N
                matrix=np.array(list(freq));probs=np.array(list(freq.values()))
                draw=rng.multinomial(n,probs/probs.sum(),size=30000)@matrix
                ok=draw[:,0]<=B
                row['n'+str(B)]=n;row['rate'+str(B)]=np.mean(ok&(draw[:,1]<=test))
                row['over'+str(B)]=1-ok.mean()
            print(row,flush=True)
            results.append(row)
    with (D/'sd-power.csv').open('w') as f:
        w=csv.DictWriter(f,results[0].keys());w.writeheader();w.writerows(results)
if __name__=='__main__':main()
