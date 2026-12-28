"""Convex projection for stopped nonhit marks. Exact rational dual verification."""
from rigorous import *
from math import prod,gcd,comb,log
from scipy.optimize import minimize
from scipy.special import logsumexp
from solver import support,candidates
from fractions import Fraction as F
from functools import reduce
from profile import save
def lcm(a,b):return a*b//gcd(a,b)
@lru_cache(None)
def coeff(n):
    z=[comb(n+j-1,j) for j in range(17)]
    # Coefficients in (n+1)Z'^2 - n Z Z''.
    assert all(sum(a*b*((n+1)*k*j-n*j*(j-1)) for k,a in enumerate(z) for j,b in enumerate(z) if k+j==d)>=0 for d in range(2,33))
    return z
def tangent(n,AW,h):
    z=coeff(n)
    Z=sum(a*h**i for i,a in enumerate(z))
    d=sum(i*a*h**(i-1) for i,a in enumerate(z) if i)
    # Floor inverse nth root to a denominator of 10^13.
    scale=10**13; u=round(float(AW/Z)**(1/n)*scale)
    def works(u):return F(u,scale)**n*Z<=AW
    while not works(u):u-=1
    while works(u+1):u+=1
    b=F(u,scale)*d/(n*Z)
    return F(u,scale)+b*h, b
def approx(n,AW,w):
    # Cutting planes. Minimize a nonnegative supporting penalty on the acceptance set.
    z=np.log(np.array(coeff(n),float));i=np.arange(17)
    def tan(h):
        lp=z+i*np.log(h)
        lz=logsumexp(lp)
        r=np.exp((np.log(float(AW))-lz)/n)
        b=r*(i@np.exp(lp-lz))/(n*h)
        return r+b*h,b
    P,L=candidates(16)
    L=L.copy()
    def weights(y):
        h,k=y
        a,b=tan(h)
        v=np.r_[w.copy(),0.]
        v[4:6]=b
        return k*v+np.eye(10)[9],a*k
    y=[22/n,1.45]
    def envelope(y):
        d,e=weights(y)
        return (L@d).max()-e
    for j in range(14):
        r=minimize(envelope,y,method='Nelder-Mead',options={'xatol':1.e-9,'fatol':1.e-11,'maxiter':150},bounds=[(.003,.18),(.1,4.)])
        y=r.x
        d,e=weights(y)
        val,atom=support(d,n=20)
        gap=val-e-r.fun
        if gap<1e-8:break
        L=np.vstack([L,law(atom[None,:])])
    return y,max(val-e,r.fun)
def rational_upper(n,AW,w):
    y,guess=approx(n,AW,np.array(w,float))
    h,k=[F(round(x*1.e8),10**8) for x in y]
    a,b=tangent(n,AW,h)
    d=[k*v for v in w]+[F(1)]
    d[4]=d[5]=k*b
    # Use outward rounding. All cell coordinates are nonnegative.
    scale=10**10
    ints=[-(-v.numerator*scale//v.denominator) for v in d]
    for j in range(24):
        upper=int(np.ceil((guess+float(a*k)+1e-7*2**j)*scale))
        flag,nodes=verify(ints,upper)
        if flag:break
    assert flag
    U=F(upper,scale)-k*a
    return dict(n=n,AW=str(AW),h=str(h),k=str(k),slope=float(b),dual=ints,top=upper,nodes=nodes,upper=float(U),exact=str(U))
def compute(m,tag,alpha,raw):
    obs,options=tables(m)
    w=list(map(F,raw));shape={}
    for c in options:
        n=int(sum(c)-sum(c[4:6]))
        aw=F(alpha)*prod(v**int(j) for v,j in zip(w,c) if v>0)
        shape[n]=min(shape.get(n,aw),aw)
    results=[rational_upper(n,aw,w) for n,aw in shape.items()]
    u=max(results,key=lambda r:r['upper'])
    print(m,tag,alpha,round(u['upper'],8),'n',u['n'],'nodes',sum(r['nodes'] for r in results),flush=True)
    return dict(model=m,score=tag,alpha=alpha,weights=','.join(map(str,raw)),upper=u['upper'],worst_n=u['n']),results
scores={'plain':[1,1,1,1,0,0,1,1,1],'third':[1,1,'.75',2,0,0,'.75',1,1],'tail':[1,1,1,1,0,0,'.5',1,1]}
if __name__=='__main__':
    details=[];summary=[]
    for m in ['goedel','deepseek']:
        for tag,raw in scores.items():
            for alpha in (['.05'] if tag=='plain' else ['.05','.025']):
                s,r=compute(m,tag,alpha,raw);details.append([s,r]);summary.append(s)
                save('bounds.csv',summary)
                (D/'dual.json').write_text(json.dumps(details,indent=1))
