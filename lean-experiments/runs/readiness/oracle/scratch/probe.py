import numpy as np
from scipy.optimize import linprog, minimize
def design(u,v,a):
    q=u*a+v*(1-a)
    def f(x):
        b=x*(1-x)
        return np.array([(1-x)**2,x**3,2*b*(1-q),x*b*(1-q),1.5*b*q,1.5*x*b*q,.5*(1-x)*b*q,x*np.maximum(q-x*x,0)])
    return (a*f(u)+(1-a)*f(v)).T
def grid(n=40):
    z=np.linspace(0,1,n+1)
    u,v,a=np.meshgrid(z,z,z,indexing='ij')
    keep=(u<v)&(a>0)&(a<1)|(u==v)&(a==0)
    return np.array([u[keep],v[keep],a[keep]])
# counts remove unknown for likelihood illustration
counts=np.array([[76,249,5,5,10,6,1],[290,232,19,0,10,5,0]])
def mle(c):
    # conditional split coins 3x:3y:(x-y), with ratio y/x chosen by ML
    from scipy.optimize import minimize_scalar
    a,b,d=c[-3:]; k=a+b+d
    t=minimize_scalar(lambda t:k*np.log(4+2*t)-b*np.log(t)-d*np.log(1-t),bounds=(1e-12,1-1.e-12),method='bounded',options={'xatol':1.e-13}).x if d else 1.
    return np.r_[c[:4],k*np.array([3,3*t,1-t])/(4+2*t)]/sum(c)
if __name__=='__main__':
    nodes=grid()
    M=design(*nodes)
    for c in counts:
        p=mle(c)
        print('mle',p,'pi',sum(p[4:6])/1.5)
        for s in [1,-1]:
            res=linprog(-s*M[:,-1],A_eq=M[:,:7].T,b_eq=p,method='highs')
            print(res.message)
            if res.success:
                print(-s*res.fun,-s*res.eqlin.marginals)
                print(np.c_[nodes[:,res.x>1e-7].T,res.x[res.x>1e-7]])
