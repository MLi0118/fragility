"""Exact (up to floating point) finite power and small simulation cross-checks."""
from designs import (np,OUT,Graph,scenarios,failed,law,latent,pmf,pi,w4,keys)
from study import f,r,s,t,costs,w3,mix3
from scipy.stats import binom,beta
from scipy.optimize import brentq
from scipy.fft import rfft,irfft
from functools import lru_cache
import csv
def save(name,rows):
    with (OUT/name).open("w",newline="") as out:
        w=csv.DictWriter(out,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
alpha=.05
delta=.02
NMAX=1000
budget=np.array([450,900,1650])
seed=971326
rng=np.random.default_rng(seed)
# under G >= delta the event probabilities are at least a * threshold[L].
threshold={3:1-np.sqrt(1-delta),4:brentq(lambda z:z-4*z**3-delta,0,.25)}
def dist(z,y,c):
    arr=np.zeros((2,9))
    for i,p in enumerate([1-y,y]):
        np.add.at(arr[i],np.rint(2*c).astype(int),z*p)
    return arr
def baseline(pop):
    z=pmf(pop)
    k=f+s+t
    v=dist(z,r*(k==2),1+1.5*r+.5*r*((f+s)>=1))
    # heads: any mixed block. When the first two pass, a third is needed too.
    u=dist(z,r*((k==2)|(k==1)),costs['sym4'])
    return {'stage4':(4,1.,dist(z,w4,costs['stage4'])),
            'sym3':(3,2.,dist(z,mix3,costs['sym3'])),
            'old4':(4,1.5,.5*(u+v))}
@lru_cache(None)
def critical(L,a):
    # For each k retain only the smallest valid planned N.
    p=threshold[L]*a
    n=np.arange(1,NMAX+1)
    c=binom.ppf(alpha,n,p).astype(int)-1
    c+=(binom.cdf(c+1,n,p)<=alpha)
    out=[(int(n[i]),int(c[i])) for i in np.where(np.diff(c,prepend=-1)>0)[0]]
    for i,(j,h) in enumerate(out):
        assert h==i and binom.cdf(h,j,p)<=alpha<binom.cdf(h,j-1,p)
    return out

def power(d,n,k,b=budget):
    # Joint law of total charges up to the (n-k)th clean report, with <=k hits.
    # All costs in half-units. Frequency-domain negative binomial convolution.
    R=n-k
    size=1<<int(8*n).bit_length()
    clean,hit=rfft(d,n=size)
    fac=np.ones_like(hit)
    series=fac.copy()
    for j in range(1,k+1):
        fac*=hit*((R+j-1)/j)
        series+=fac
    mass=irfft(clean**R*series,n=size)
    assert np.min(mass)>-1.e-10
    assert abs(mass.sum()-binom.cdf(k,n,d[1].sum()))<1.e-9
    return np.clip(np.cumsum(mass)[np.minimum(2*b,size-1)],0,1)
def plan(L,a,d):
    opts=critical(L,a)
    curves=np.array([power(d,n,k) for n,k in opts])
    return [(opts[j][0],opts[j][1],float(curves[j,i])) for i,j in enumerate(curves.argmax(0))]
def mc(d,n,k,B,reps=600):
    # Simulate iid (hit,cost) pairs, then observe only up to the cap.
    arr=rng.choice(18,(reps,n),p=d.ravel()/d.sum())
    clean=np.cumsum((arr<9)&(np.cumsum(arr%9,1)<=2*B),1)[:,-1]
    return np.mean(clean>=n-k)
def cost(d):return np.arange(9)@d.sum(0)/2
def details(g,m,a):
    z=g.solve(g.cost(m),a)
    d=g.dist(m)@z.x
    d[abs(d)<1e-13]=0
    assert np.min(d)>=0 and abs(d.sum()-1)<1e-10 and abs(d[1].sum()-a*(m@g.target))<1e-10
    # Every LP dual furnishes a lower affine support of the cost curve.
    dual=z.eqlin.marginals
    return d,dual[0],dual[-len(keys):]@g.target,z.x

@lru_cache(None)
def upper_grid(L):
    # Smallest a making an (n,k) test valid by the given calibration.
    n,k=np.meshgrid(np.arange(1,NMAX+1),np.arange(0,1+len(critical(L,float(L/(L-2))))))
    req=beta.isf(alpha,k+1,n-k)/threshold[L]
    ok=(req<=L/(L-2))
    return n[ok],k[ok],req[ok]
def bound(L,rate,cuts):
    n,k,a=upper_grid(L)
    p=binom.cdf(k,n,np.clip(a*rate,0,1))
    c=np.maximum.reduce([y+slope*a for y,slope in cuts])-1e-8
    # Passing requires at least n-k completed units, regardless of their labels.
    def cap(B):
        cost_tail=np.exp(-2*np.maximum(0,(n-k)*c-B)**2/((n-k)*(L-1)**2))
        return np.minimum(p,cost_tail).max()
    return list(map(cap,budget))

pops={k:scenarios[k] for k in ('rare','moderate','frequent','small_gain','boundary','unsafe')}
pops['easy']=[failed(.30,[.96],[1])]
pops['hard']=[failed(.90,[.994],[1])]
pops['very_hard']=[failed(.95,[.994],[1])]
def main():
    rows=[]; checks=[]; controls=[]; transfers=[]; ceilings=[]; policies=[]
    graphs={L:Graph(L) for L in [3,4]}
    for L,g in graphs.items():
        assert abs(-g.solve(0*g.cost(law(pops['moderate']))).fun-L/(L-2))<1e-10
    for name,pop in pops.items():
        print(name,flush=True)
        m=law(pop)
        gain=sum(w*x*max(q-x*x,0) for w,q,x in latent(pop))
        rates={L:m@g.target for L,g in graphs.items()}
        assert abs(rates[4]-pmf(pop)@w4)<1e-10
        controls.append(dict(case=name,gain=gain,pi=rates[4],e=rates[3],fresh_fail=m[1]))
        def add(method,L,a,d):
            assert abs(d[1].sum()-a*rates[L])<1.e-10
            assert d[1].sum()+1.e-12>=a*threshold[L] or gain<delta-1.e-12
            for B,(n,k,v) in zip(budget,plan(L,a,d)):
                rows.append(dict(case=name,budget=B,method=method,L=L,a=a,mean_cost=cost(d),
                                 N=n,k=k,power=v,no_cap=binom.cdf(k,n,d[1].sum())))
                if B==1650 and method in ['old4','LP4_1.50','LP4_2.00','LP3_3.00','stage4']:
                    checks.append(dict(**rows[-1],mc=mc(d,n,k,B)))
        for method,(L,a,d) in baseline(pop).items():add(method,L,a,d)
        for L,g in graphs.items():
            cuts=[]
            scales=np.arange(10,41,1)/20 if L==4 else np.arange(10,31)/10
            for a in scales:
                d,y,slope,x=details(g,m,a)
                cuts.append((y,slope))
                method=f"LP{L}_{a:.2f}"
                if name in ('moderate','easy','hard') and a in (L/(L-2),1.5) and L==4:
                    for (state,label,_),v in zip(g.actions,x):
                        if v>1.e-9:
                            policies.append(dict(case=name,method=method,state=state,action=label,flow=v))
                add(method,L,a,d)
                if name=='moderate' and a in (L/(L-2),1.5) and L==4:
                    n,k,_=plan(L,a,d)[-1]
                    for alt,p2 in pops.items():
                        z=g.dist(law(p2))@x
                        transfers.append(dict(train=name,test=alt,method=method,N=n,k=k,budget=1650,
                                        power=power(z,n,k)[-1],mean_cost=cost(z)))
            for B,hi in zip(budget,bound(L,rates[L],cuts)):
                rec=max((t for t in rows if t['case']==name and t['budget']==B and t['L']==L),key=lambda r:r['power'])
                assert rec['power']<hi+1e-8
                ceilings.append(dict(**rec,upper=hi))
    for file,data in [('results',rows),('summary',ceilings),('simulation',checks),('transfer',transfers),('policies',policies),('populations',controls)]:
        save(file+'.csv',data)
    print('largest absolute simulation gap',max(abs(t['power']-t['mc']) for t in checks))
if __name__=='__main__':main()
