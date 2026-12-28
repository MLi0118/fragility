from model import *
from scipy.optimize import minimize
from scipy.special import xlogy
from functools import lru_cache
@lru_cache(None)
def candidates(n):
    P=grid(n)
    return P,law(P)
def jac(P):
    return np.array([law(P+1.e-23j*d).imag*1.e23 for d in np.eye(5)[:3]])
def obj(c,p):return np.sum(xlogy(c,c/(sum(c)*np.maximum(p[:9],1e-50))))
def support(d,n=12):
    P,L=candidates(n)
    v=L@d
    best=-np.inf
    for k in [0,1,2,3]:
        subset=(2*P[:,3]+P[:,4])==k
        z=P[np.argmax(np.where(subset,v,-np.inf))]
        def f(x):
            t=np.r_[x,z[3:]][None,:]
            return -(law(t)@d)[0],-(jac(t)@d)[:,0]
        res=minimize(f,z[:3],jac=True,method='L-BFGS-B',bounds=[(0,1)]*3,options={'ftol':1e-15,'gtol':1e-11})
        if -res.fun>best:best=-res.fun;sol=np.r_[res.x,z[3:]]
    return best,sol
def fit(c,t=0,tol=1e-7,n=12,start=None):
    c=np.asarray(c)
    p=c/sum(c)
    def val(m):return float(xlogy(p,np.maximum(m[:9],1.e-50)).sum()+t*m[-1])
    def grad(m):return np.r_[p/np.maximum(m[:9],1.e-50),t]
    P=np.array([[.55,0,1,1,1],[.5,0,.93,1,0],[.5,0,.04,1,0],[.5,.6,1,0,1],
                [.5,.6,1,0,0],[0.,0.,.98,0,0],[0.,0.,.02,0,0],[.5,0,.8,0,0]],float)
    if start is not None:P=start.copy()
    weights=np.ones(len(P))/len(P)
    for step in range(24):
        B=law(P)
        eq=dict(type='eq',fun=lambda w:w.sum()-1,jac=lambda w:np.ones(len(w)))
        res=minimize(lambda w:(-val(w@B),-B@grad(w@B)),weights,jac=True,method='SLSQP',bounds=[(0,1)]*len(P),constraints=eq,options={'ftol':1e-14,'maxiter':200})
        weights=res.x
        keep=weights>1e-9
        weights=weights[keep];weights/=sum(weights);P=P[keep];k=len(P)
        def unpack(s):return s[:k],np.c_[s[k:].reshape(k,3),P[:,3:]]
        def both(s):
            w,T=unpack(s);B=law(T)
            m=w@B;d=grad(m)
            return -val(m),-np.r_[B@d,((jac(T)@d)*w).T.ravel()]
        eq=dict(type='eq',fun=lambda w:w[:k].sum()-1,jac=lambda w:np.r_[np.ones(k),np.zeros(3*k)])
        res=minimize(both,np.r_[weights,P[:,:3].ravel()],jac=True,method='SLSQP',bounds=[(0,1)]*(4*k),constraints=eq,options={'ftol':1e-14,'maxiter':200})
        if res.fun<-val(weights@law(P))+1e-12:
            weights,P=unpack(res.x)
            weights/=sum(weights)
        m=weights@law(P);df=grad(m)
        maxval,best=support(df,n)
        gap=maxval-df@m
        if gap<tol or step==23:break
        P=np.vstack([P,best]);weights=np.r_[weights,0.]
    return dict(c=c.tolist(),t=float(t),loss=float(obj(c,m)),m=m.tolist(),gap=float(gap),
                pts=P.tolist(),weights=weights.tolist(),dual=df.tolist())
if __name__=='__main__':
 for model in ['goedel','deepseek']:
    c,b=tables(model)
    for t in [0,.05,.25,.45,.7]:
        res=fit(c,t)
        print(model,t,'D',res['loss'],'G',res['m'][-1],'pi',sum(res['m'][4:6])/1.5,'gap',res['gap'],flush=True)
        print(np.c_[res['weights'],res['pts']].round(5))
