"""Descriptive planning uncertainty, depths and sample requirements. Fixed power conditional on a law."""
from forecast import *
from scipy.stats import binom
from collections import Counter
def estimates(ds,t):
    n=len(ds)
    rows=[]
    for d in ds:
        f=flag(d,'all')
        z=counts(d,t) if f==1 else None
        if z is None:
            v=int(f!=0)
            rows.append([v,v,v,-4*v,v])
        else:
            v=coeff(t,*z)[1]
            rows.append([float(ordered_coeff(t,*z)/v),float(score(t,*z)),
                         float(max(F(0),lower_coeff(t,*z))/v),
                         float(lower_coeff(t,*z)/v),0])
    y=np.array(rows)
    opt=empirical(ds,t,'all','0.18')
    print('depth',t,'ordered RB,closed,clipped lower (diagnostic),signed,unknown,LP',np.round(np.r_[y.mean(0),opt.mean()]*50,4))
    return y,opt
def powerbatch(n,cut,one,half):
    a,b=20,9
    h=np.arange(min(cut//b,n)+1)[None,:]
    return (binom.pmf(h,n,half[:,None])*binom.cdf((cut-b*h)//a,n-h,(one/(1-half))[:,None])).sum(1)
def mixture(tag):
    ds=records(tag)
    rng=np.random.default_rng(809022)
    stats(ds)
    for mode in ('thin','all'):
        hit=[d for d in ds if flag(d,mode)==1]
        print(mode,'cleared by 1,4,8,12,16,32',[sum((path(d,t) or 0)>0 for d in hit) for t in (1,4,8,12,16,32)])
    out=[]
    for t in (4,8,12,16):
        y,s=estimates(ds,t)
        for k,h in np.ndindex(t+2,2*t+5):
            v=coeff(t,k,h)[1]
            assert abs(lower_coeff(t,k,h))<=4*v
        keep=np.nonzero(s)[0]
        p=np.r_[np.ones(len(keep))/len(s),1-len(keep)/len(s)]
        z=rng.multinomial(len(s),p,size=4000)[:,:-1]/len(s)
        one,half=(z@np.maximum(2*s[keep]-1,0),z@(2*np.minimum(s[keep],1-s[keep])))
        oo,hh=rounding(s,np.full(len(s),1/len(s)))
        print('forecast gain proxy, central 90% bootstrap pp',t,np.round(np.quantile(50*one+25*half,[.05,.5,.95]),3))
        for n in (720,960,1200,1440,1680,1920,2160,2400):
            c=cutoff(n,20,9)
            q=powerbatch(n,c,one,half)
            assert abs(powerbatch(n,c,np.array([oo]),np.array([hh]))[0]-power(n,20,9,c,oo,hh))<1e-9
            lo,mid,hi=np.quantile(q,[.05,.5,.95])
            out.append(dict(tag=tag,t=t,n=n,power=power(n,20,9,c,oo,hh),p05=lo,p50=mid,p95=hi,mean_over_boot=q.mean(),
                        one=oo,half=hh,cut=c))
        print('N,power,p05,p95,mean',[(x['n'],*(round(x[k],3) for k in ('power','p05','p95','mean_over_boot'))) for x in out[-8::2]],flush=True)
    save(tag+'-bootstrap.csv',out)
    if tag=='dev':
        def policies(d):
            a,r,s,u=d['ends']
            for b in [d['b']] if d['b']!=-1 else [0,1]:
                for aa,ss,rr in itertools.product(*[[x] if x!=-1 else (0,1) for x in [a,s,r]]):
                    yield (1-aa*b,1-aa*(b if d['absorbed'] else rr*ss))
        print('live original losses',sum(d['ends'][0]==1 and not d['absorbed'] for d in ds))
        x=[np.array(list(policies(d))) for d in ds]
        for q in (np.min,np.max):
            print(q.__name__,sum(q(a,axis=0) for a in x),sum(q(a[:,0]-a[:,1]) for a in x))
if __name__=='__main__':mixture(sys.argv[1])
