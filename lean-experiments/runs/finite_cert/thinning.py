"""Exploratory paired check of an exchangeable randomized witness."""
from study import (np,scenarios,pmf,f,r,s,t,w4,transforms,cp,ALPHA,DELTA,binom,
                   SIZES,SEED,REPS,summary,save,latent,costs)
def main():
    rows=[]
    rng=np.random.default_rng(SEED+1)
    k=f+s+t
    # independent fair coin if k=1. Equivalently reveal coin before last draw.
    keep=r*((k==2)+.5*(k==1))
    for name,pop in scenarios.items():
        truth=sum(w*x*max(0.,q-x**2) for w,q,x in latent(pop))
        probs=pmf(pop)
        assert abs(probs@keep-1.5*(probs@w4))<1.e-10
        # With two sibling misses always draw the last. Otherwise one coin
        # side already determines the event, even before the last draw.
        cost=probs@(1+1.5*r+.25*r*(1+f*s))
        for n in [*SIZES,int(1650/cost)]:
            limit=transforms((2/3)*cp(n,ALPHA)[1])
            cutoff=int((limit<=DELTA).sum()-1)
            power=binom.cdf(cutoff,n,probs@keep)
            x=rng.binomial(n,probs@keep,REPS)
            row=summary(name,n,'thinned4',limit[x],truth,cost,power)
            row['budget']='fixed_N' if n in SIZES else 'matched'
            row['threshold']=cutoff
            rows.append(row)
    save('thinning.csv',rows)
if __name__=='__main__':main()

def thresholds():
    from scipy.stats import beta
    records=[]
    for n in SIZES:
        for m,scale in [('stage4',1.),('thinned4',1.5)]:
            u=cp(n,ALPHA)[1]/scale
            if m=='thinned4': u=transforms(u)
            for margin in [.01,.02,.03,.05]:
                c=int((u<=margin).sum()-1)
                ceiling=beta.isf(.8,c+1,n-c)/scale if c>=0 else None
                if c>=0: assert abs(binom.cdf(c,n,ceiling*scale)-.8)<1e-8
                records.append(dict(N=n,method=m,margin_pp=margin*100,largest_qualifying_count=c,exclusive_rate_for_80pct=ceiling))
    save('thresholds.csv',records)
if __name__=='__main__': thresholds()
