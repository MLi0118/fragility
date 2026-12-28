"""Simple synthetic planning scenarios. Forecasts do not establish power on a real workload."""
import sys
from optimize import *
def rounding(s,p):
    z=2*np.minimum(s,1-s)
    return p@np.maximum(0,2*s-1),p@z
def previous(t,mode,variant,model='deepseek',rate=None):
    # Gate law of old hits. Plug-in smoothed binomial rates approximate a random flagged prefix.
    p=law(t,*old(model)).ravel()
    a,b=basis(t,mode)
    p=p*np.asarray(b,float)
    if variant=='algebra':
        s=np.array([float(score(t,*ij,mode)) for ij in np.ndindex(t+2,2*t+5)])
    else:
        tab=read(D/f'table-{t}-{mode}-{variant}.json')
        assert not verify(tab)
        s=np.array(tab['values'])/tab['scale']
    one,half=rounding(s,p)
    if rate is None:rate=17*2/(1.5*(558 if model=='deepseek' else 353))
    return one*rate,half*rate,p.sum()*rate
def empirical(ds,t,mode,variant):
    n=len(ds); s=[]
    if variant!='algebra':
        tab=read(D/f'table-{t}-{mode}-{variant}.json')
        assert not verify(tab)
    for d in ds:
        f=flag(d,mode)
        if f!=1: v=int(f==-1)
        elif variant=='algebra':v=float(value(d,t,mode))
        else:
            kh=counts(d,t)
            v=1 if kh is None else tab['values'][kh[0]*(2*t+5)+kh[1]]/tab['scale']
        s.append(v)
    return np.array(s)
def curve_for(tag,nlist,params,model='deepseek',a=20,b=9):
    ds=records(tag) if tag!='old' else None
    m=list()
    for t,mode,variant in params:
        if ds is None:
            one,half,trigger=previous(t,mode,variant,model)
            ref=.1
        else:
            s=empirical(ds,t,mode,variant)
            one,half=rounding(s,np.ones(len(s))/len(s))
            trigger=np.mean([flag(d,mode)==1 for d in ds])
            ref=np.mean([d['k'] in [1,2,3] and (mode=='all' or d['k']!=1 or d['coin']) for d in ds])
        for n in nlist:
            c=cutoff(n,a,b)
            k=int(binom.ppf(.05,n,.04))-1
            m.append(dict(tag=tag,n=n,mode=mode,rule=variant,t=t,one=one,half=half,upper=(one+half*.5)/2,trigger=trigger,
                    nominal_cost=n*(2.5+ref+2*t*trigger),cut=c,power=power(n,a,b,c,one,half),
                    binary=binom.cdf(k,n,one+half*.5)))
    return m
if __name__=='__main__':
    tag=sys.argv[1]
    params=list(itertools.product([2,4,8,12,16],['all','thin'],['algebra','0.18','0.0']))
    rows=curve_for(tag,[480,720,960,1200,1440,1680,1920,2160,2400],params)
    save(tag+'-designs.csv',rows)
    for t in [2,4,8,12,16]:
        for v in ['algebra','0.18']:
            m=[r for r in rows if r['t']==t and r['rule']==v and r['mode']=='all']
            print(t,v,*(round(m[0][k],4) for k in ('upper','trigger')),[(r['n'],round(r['power'],3),round(r['nominal_cost'])) for r in m[1::2]])
