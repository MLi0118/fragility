"""Oracle choice of the nonhit score. This deliberately relaxes statistical validity."""
from solver import *
from certificate import coeff, rational_upper
from profile import save
from scipy.special import logsumexp
from fractions import Fraction as F
def cells(z):
    # A small feasible support for a lower witness. The dual uses all supports.
    a,x,b,y,p,l,r=z
    return np.array([p*r,p*(1-r),(1-p)*l,(1-p)*(1-l)])@law(np.array([[a,x,1,0,1],[a,x,1,0,0],[b,0,y,1,0],[b,0,y,0,0]]))
def opt(c):
    c=np.array(c);c[4:6]=0
    n=int(sum(c));t=c/n
    a=np.array(coeff(n),float)
    def feasible(z):
        p=cells(z)
        return (np.log(a@(sum(p[4:6])**np.arange(17)))-np.log(.05))/n-np.sum(xlogy(t,t/np.maximum(p[:9],1.e-50)))
    start=([[.13,.65,.75,.82,.72,.47,.015],[.18,.62,.79,.72,.74,.5,.02],[.2,.6,.75,.9,.65,.4,.02]]
           if n<400 else [[.18,.8,.41,.054,.45,1,.12],[.35,.79,.41,.05,.45,1,.15],[.12,.71,.68,.087,.43,.6,.12]])
    attempts=[]
    for s in start:
        res=minimize(lambda z:-cells(z)[-1],s,method='SLSQP',bounds=[(0,1)]*7,
           constraints={'type':'ineq','fun':lambda z:feasible(z)-1e-9},options={'ftol':1.e-14,'maxiter':300})
        if feasible(res.x)>0:attempts.append(res)
    assert attempts
    z=min(attempts,key=lambda r:r.fun).x
    p=cells(z);w=t/np.maximum(1.e-80,p[:9])
    w=w*(1-sum(p[4:6]))
    rw=[F(round(v*1e7),10**7) for v in w]
    assert all(u>0 or k==0 for u,k in zip(rw,c))
    aw=F(1,20)
    for u,k in zip(rw,c):aw*=u**int(k)
    bound=rational_upper(n,aw,rw)
    assert bound['upper']>p[-1]-1e-9
    return dict(witness=z.tolist(),weights=list(map(str,rw)),counts=c.tolist(),dual=bound,
        feasible=float(feasible(z)),lower=float(p[-1]),upper=bound['upper'],gap=bound['upper']-p[-1])
if __name__=='__main__':
    data={};summary=[]
    for m in ('goedel','deepseek'):
        options=tables(m)[1]
        for j,c in enumerate(options):
            name=m+'-'+str(j+1)
            try:r=opt(c)
            except Exception as ex:
                print(name,ex,flush=True);continue
            data[name]=r
            summary.append(dict(label=name,**{k:r[k] for k in ('lower','upper','gap')}))
            print(summary[-1],flush=True)
            save('hindsight.csv',summary)
            (D/'hindsight.json').write_text(json.dumps(data,indent=1))
