"""Analytical supplements, no large-sample workloads."""
import numpy as np
from scipy.special import rel_entr
from scipy.optimize import brentq
from study import (scenarios, failed, pmf, f,r,s,t, bits, ALPHA, SIZES, cp, methods, costs, binom,
                   save, latent)

def kl(p,q):
    return max(0.,rel_entr(p,q).sum())
def binary(a):
    return kl([a,1-a],[ALPHA,1-ALPHA])
def limit(n,d):
    if d<1e-13:return ALPHA
    return 1 if d*n>=binary(1) else brentq(lambda a:binary(a)-d*n,ALPHA,1)
def full_block(pop):
    k=bits.sum(1)
    return sum(w*((xs**k[:,None]*(1-xs)**(4-k[:,None]))@p) for w,xs,p in pop)
def check_gain(pop):
    return sum(w*x*max(0.,q-x**2) for w,q,x in latent(pop))
def indistinguishable():
    rows=[]
    for name,b in [('A',scenarios['B']),('flat',[failed(.5,[.64,.84],[.45,.55])])]:
        a=scenarios[name]
        assert check_gain(a)<1e-12 and check_gain(b)>.02
        p1,p2=pmf(a),pmf(b)
        # Identical original and fresh rates. Early successes provide no
        # information in these pairs when suffix generation is then skipped.
        assert np.allclose(p1.reshape(8,2).sum(1),p2.reshape(8,2).sum(1))
        d31=kl(p1,p2)
        d4=kl(full_block(a),full_block(b))
        for strategy,d in [('staged4',kl(p1[f*r==1],p2[f*r==1])),
                           ('after_F',kl(p1[f==1],p2[f==1])),
                           ('complete_31',d31),('balanced_all4',(d31+d4)/5),
                           ('complete_4',d4)]:
            if d<1.e-13:d=0.
            rows.append(dict(case=name,challenger_gain_pp=100*check_gain(b),strategy=strategy,
                          divergence=d,min_N_80=np.ceil(binary(.8)/d) if d else 'infinite',
                          **{'power_cap_'+str(n):limit(n,d) for n in SIZES}))
    save('information.csv',rows)
def cost_matched():
    rows=[]
    for name in ['rare','moderate','small_gain']:
        p=pmf(scenarios[name])
        for method,(obs,transform) in methods.items():
            if method=='cubic4':continue
            cost=p@costs[method]
            n=int(1650/cost)
            assert 200<=n<=1000
            cutoff=int(np.sum(transform(cp(n,ALPHA)[1])<=.02)-1)
            rows.append(dict(case=name,method=method,cost=cost,N=n,threshold=cutoff,
                         power=binom.cdf(cutoff,n,p@obs)))
    save('equal_cost.csv',rows)
if __name__=='__main__':
    indistinguishable()
    cost_matched()
