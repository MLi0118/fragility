"""Optimistic check using both hit and nonhit labels, with all 1888 sites."""
from hindsight import *
from scipy.stats import binom
from math import prod,comb
def score(c, p):
    r=sum(c[4:6]);n=sum(c)-r
    h=p[4]+p[5]
    normal=np.array([n/(1-h)]*4+[r/h]*2+[n/(1-h)]*3)
    return binom.logcdf(16,int(n)+16,h)-np.sum(xlogy(c,c/np.maximum(p[:9]*normal,1e-100)))
def simple(z):
    a,x,b,y,p,l,r=z
    masses=np.array([p*r,p*(1-r),(1-p)*l,(1-p)*(1-l)])*1888
    nums=np.floor(masses).astype(int)
    nums[np.argsort(nums-masses)[:1888-sum(nums)]]+=1
    pts=np.array([[a,x,1,0,1],[a,x,1,0,0],[b,0,y,1,0],[b,0,y,0,0]])
    return nums,pts
def exact(c,nums,points):
    probs=[F(0)]*10
    for k,(a,u,v,l,r) in zip(nums,points):
        a,u,v=map(lambda x:F(str(round(float(x),9))),(a,u,v))
        q=a*u+(1-a)*v
        for x,pr,t in [(u,a,int(l)),(v,1-a,int(r))]:
            b=x*(1-x)
            row=[(1-t)*(1-x)**2,(1-t)*x**3,2*(1-q)*b,(1-q)*x*b,3*q*b/2,3*q*x*b/2,
                 q*b*(1-x)/2,t*(1-x),t*x,x*max(0,q-x*x)]
            probs=[s+F(int(k),1888)*pr*v0 for s,v0 in zip(probs,row)]
    assert sum(probs[:9])==1
    r=int(sum(c[4:6]));n=int(sum(c)-r)
    h=probs[4]+probs[5]
    pv=sum(F(comb(n+i-1,i))*h**i for i in range(17))
    for j,ct in enumerate(c):
        if ct:pv*= (probs[j]*(r/h if j in (4,5) else n)/int(ct))**int(ct)
    return probs[-1],pv
def run():
    src=json.loads((D/'hindsight.json').read_text())
    out=[]
    for m in ['goedel','deepseek']:
        for j,c in enumerate(tables(m)[1]):
            name=m+'-'+str(j+1)
            c=np.asarray(c,int)
            def gap(z):return score(c,cells(z))-np.log(.05)
            z=src[name]['witness']
            opt=minimize(lambda z:-cells(z)[-1],z,method='SLSQP',bounds=[(0,1)]*7,
                constraints=dict(type='ineq',fun=lambda z:gap(z)-.025),options={'ftol':1e-12,'maxiter':300})
            nums,pts=simple(opt.x)
            g,pv=exact(c,nums,pts)
            print(name,float(g),float(pv),flush=True)
            out.append(dict(label=name,hits=int(sum(c[4:6])),gain=float(g),best_p_ratio=float(pv),
                          exceeds=bool(g>F(1,50) and pv>F(1,20)),counts=' '.join(map(str,nums)),
                          atoms=' '.join(str(round(float(v),9)) for v in [*pts[0,:2],pts[2,0],pts[2,2]])))
    save('allmarks.csv',out)
if __name__=='__main__':run()
