import numpy as np
from scipy.optimize import minimize
from probe import design,counts,grid
from scipy.special import xlogy

def fmat(x):
    return design(*x.T)
def target(c):
    return np.einsum('i,i',c,np.log(np.maximum(c,1)/sum(c)))
def opt(c,tilt=0,restrict=False,n=15,eps=1e-7,show=False):
    # maximize log likelihood + n*tilt*G
    pts=grid(n).T
    def mat(pts):return fmat(pts)
    if restrict:
        def mat(pts):
            x,y,z=pts.T
            return design(0*x,y,1-z*y)
    A=mat(pts)
    pts=pts[[0,-1,len(pts)//2]]
    # Add initial complete support
    pts=np.vstack([pts,[.2,.8,.5],[.4,.4,0],[.7,.7,0],[0,1,0]])
    weights=np.ones(len(pts))/len(pts)
    p=c/sum(c)
    def val(m):return float(xlogy(p,np.maximum(m[:7],1.e-50)).sum()+tilt*m[-1])
    def grad(m):return np.r_[p/np.maximum(m[:7],1.e-50),tilt]
    for epoch in range(50):
        B=mat(pts)
        r=minimize(lambda w:-val(w@B),weights,jac=lambda w:-B@grad(w@B),method='SLSQP',bounds=[(0,1)]*len(pts),constraints={'type':'eq','fun':lambda w:w.sum()-1,'jac':lambda w:np.ones(len(w))},options={'ftol':1e-14,'maxiter':400})
        weights=r.x
        keep=weights>1e-8
        pts=pts[keep];weights=weights[keep];weights/=weights.sum()
        k=len(weights)
        def par(v):return v[:k]@mat(v[k:].reshape(-1,3))
        res=minimize(lambda v:-val(par(v)),np.r_[weights,pts.flatten()],method='SLSQP',bounds=[(0,1)]*(4*k),constraints={'type':'eq','fun':lambda v:v[:k].sum()-1},options={'ftol':1e-14,'maxiter':200})
        if res.success or res.fun < -val(weights@mat(pts)):
            weights=res.x[:k];weights/=weights.sum();pts=res.x[k:].reshape(-1,3)
        m=weights@mat(pts)
        df=grad(m)
        est=A@df
        best=(-est.max(),grid(n).T[est.argmax()])
        for start in [best[1],*pts]:
            result=minimize(lambda v:-float(mat(v.reshape(-1,3))[0]@df),start,method='L-BFGS-B',bounds=[(0,1)]*3,options={'ftol':1e-15})
            if result.fun<best[0]:best=(result.fun,result.x)
        gap=-best[0]-m@df
        if show:print(epoch,gap,k,val(m),m)
        if gap<eps:break
        weights=np.r_[weights,0];pts=np.vstack([pts,best[1]])
    return (target(c)-val(m)*sum(c)+tilt*m[-1]*sum(c),m,gap,pts,weights)
if __name__=='__main__':
 for c in counts:
    for tilt in [0,0,-.01,.01,.3,.6,1.0,-.5]:
        restrict=tilt==0 and False
        d,m,g,p,w=opt(c,tilt,restrict,eps=1e-6)
        print('tilt',tilt,'loss',d,'gain',m[-1],'pi',sum(m[4:6])/1.5,'gap',g,'sites',len(w),flush=True)
        if abs(tilt)<.02:print(m,np.c_[w,p])
