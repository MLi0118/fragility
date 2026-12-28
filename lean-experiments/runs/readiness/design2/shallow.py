"""Feasible null alternatives for information upper bounds on pooled shallow tests."""
from walk import *
from scipy.special import rel_entr
from scipy.optimize import minimize,brentq
from math import comb
def obs(P,m):
    a,l,h,t,u=P.T
    l=l*(1-t);h=h*(1-u)+u
    q=l*a+h*(1-a)
    def row(x,term):
        y=[comb(m,i)*x**i*(1-x)**(m-i)*(1-term) for i in range(m+1)]
        y+=[term*(1-x),term*x]
        return np.column_stack([p*b for p in y for b in (q,1-q)]+[x*np.maximum(q-x*x,0)])
    return a[:,None]*row(l,t)+(1-a)[:,None]*row(h,u)
def reference(s,m):
    z=fits[s]['mle']
    return np.array(z['weights'])@obs(np.array(z['pts']),m)
def fit(s,m,eps=.020001):
    z=fits[s]['null_witness']
    P=np.array(z['pts']+fits[s]['mle']['pts']+[[.1,.25,1,0,0],[.5,0,.99,1,1],[.5,.96,1,0,1],[.5,0,.95,1,0],[.5,.01,1,0,0]])
    p=reference(s,m)[:-1]
    k=len(P)
    def unpack(y):return y[:k],np.c_[y[k:].reshape(k,3),P[:,3:]]
    def vals(y):
        w,T=unpack(y);A=obs(T,m);v=w@A
        J=np.concatenate([A,np.array([obs(T+1.e-20j*d,m).imag*1.e20*w[:,None] for d in np.eye(5)[:3]]).transpose(1,0,2).reshape(3*k,-1)])
        return v,J
    def kl(y):
        v,J=vals(y)
        prob=v[:-1].clip(1e-30)
        return rel_entr(p,prob).sum(),-J[:,:-1]@(p/prob)
    def feasible(y):
        w,T=unpack(y);return w@obs(T,m)[:,-1]-eps
    eq=dict(type='eq',fun=lambda y:y[:k].sum()-1,jac=lambda y:np.r_[np.ones(k),np.zeros(k*3)])
    iq=dict(type='ineq',fun=feasible,jac=lambda y:vals(y)[1][:,-1])
    r=minimize(kl,np.r_[np.ones(k)/k,P[:,:3].ravel()],jac=True,method='SLSQP',bounds=[(0,1)]*(k*4),constraints=[eq,iq],options={'ftol':2e-14,'maxiter':500})
    w,T=unpack(r.x)
    w/=sum(w)
    b=w@obs(T,m)
    assert b[-1]>=.02 and min(w)>=0 and T.min()>=0 and T.max()<=1
    return dict(pts=T.tolist(),w=w.tolist(),gain=b[-1],kl=rel_entr(p,b[:-1]).sum())
def binary(p,q=.05):
    return rel_entr(p,q)+rel_entr(1-p,1-q)
if __name__=='__main__':
    out={}
    for s,B in [('goedel-0',1650),('deepseek-0',3000)]:
        for m in (3,4,6,8):
            f=fit(s,m)
            out[f'{s}_{m}']=f
            kl=f['kl']
            print(s,m,'kl',kl,'min units at .8',binary(.8)/kl,'min full budget',(m+3)/2*binary(.8)/kl)
    (D/'shallow.json').write_text(json.dumps(out,indent=1))
