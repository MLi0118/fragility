from simulate import *
from scipy.optimize import brentq
def tie_law(g,pi=None):
    # Theorem A has X=.7 w.p. .7, otherwise 0. Theorem B has X=.5 surely.
    # C always fails. Use B=.25 where matching the original two rates.
    y=.5 if pi is None else .25
    g1=y*y*(1-y)
    b=g/g1
    a=1-b if pi is None else (pi-b*g1*(1+y))/(.7**4*(1-.7**2))
    assert a>=0 and a+b<=1+1e-12
    return [(a*.7,.49,.7,0),(a*.3,.49,0.,0),(b,y,y,0),(max(1-b-a,0.),1.,1.,0)]
def rate(law,t):
    # Conditional on a gate, first clear after i comparisons requires i-th
    # increment -1. Skip-free first-passage probability P(S_i=-1)/i.
    out=0.
    for w,q,x,_ in law:
        p=q*(1-x*x);d=(1-q)*x*x
        r=np.ones(1)
        s=1.
        for i in range(1,t+1):
            r=np.convolve(r,[d,1-p-d,p])
            s-=r[i-1]/i
        out+=w*2*x*p*s
    return out
def tests():
    rows=[]
    for k,r in enumerate(read('holdout.csv')):
        if float(r['err']):continue
        law=pop(r['name']+'-0')
        g=float(gain(law))
        pi=sum(float(w*x*q*(1-x*x)) for w,q,x,t in law)
        n,j,B,t=[int(r[key]) for key in ['n','j','B','depth']]
        for label,new in [('original',law),('match',tie_law(g,pi)),('ties',tie_law(g))]:
            H=rate(new,t)
            power=sim(new,n,j,B,t,0.,6000,693010+k+(100 if label=='match' else 200)) if label!='original' else float(r['p'])
            assert abs(float(gain(new))-g)<1e-12
            rows.append(dict(model=r['name'],n=n,j=j,B=B,world=label,G=g,pi=rate(new,0)/2,depth=t,
                          retained=H,power_cap=binom.cdf(j,n,H),power_sim=power))
            print(r['name'],n,label,'H',round(H,6),'ceiling',round(binom.cdf(j,n,H),6),'MC',power,flush=True)
    save('stress.csv',rows)
    # A single shared fresh theorem type for each pair of draws, with all
    # random bits shared across the pair. Every individual stream is correct.
    # G=.02 on a workload with mixture of x=q=.5 and certain failures.
    null=[(.16,.5,.5,0),(.84,1.,1.,0)]
    h=rate(null,32)
    print('Correct marginal G, H',gain(null),h,'independent pass vs duplicated pairs under generous compute',
          binom.cdf(14,544,h),binom.cdf(7,272,h))
    # Two tests peeking at the same permanent flag stream
    p=.04
    joint=sum(binom.pmf(i,390,p)*binom.cdf(14-i,154,p) for i in range(10))
    print('Two-look union',binom.cdf(9,390,p)+binom.cdf(14,544,p)-joint)
if __name__=='__main__':tests()
