from solver import *
from scipy.special import gammaln,logsumexp
from scipy.optimize import minimize_scalar,linprog
def completions(model):
    return np.array(tables(model)[1],dtype=int)
def threshold(counts,w,b,alpha=.05):
    h=np.linspace(0,.2,1001)
    vals=[]
    for n in sorted(set(counts.sum(1)-counts[:,4:6].sum(1))):
        c=counts[(counts.sum(1)-counts[:,4:6].sum(1))==n]
        l=np.log(alpha)+(c@np.log(np.where(w>0,w,1))).min()
        k=np.arange(17); coeff=gammaln(n+k)-gammaln(n)-gammaln(k+1)
        def fun(h):
            return np.exp((l-logsumexp(coeff+k*np.log(np.maximum(h,1.e-100))))/n)+b*h
        v=minimize_scalar(fun,bounds=(0,.25),method='bounded',options={'xatol':1.e-12})
        vals.append((min(fun(0.),v.fun),v.x,n))
    return min(vals)
def best(m,w,alpha=.05):
    c=completions(m);w=np.array(w,dtype=float)
    P,L=candidates(32)
    g=L[:,-1]
    def solve(b):
        v=w.copy();v[4:6]=b
        th=threshold(c,w,b,alpha)[0]
        d=L[:,:9]@v-th
        def f(k):return (g+k*d).max()
        r=minimize_scalar(f,bounds=(0,20.),method='bounded')
        return r.fun,r.x
    r=minimize_scalar(lambda b:solve(b)[0],bounds=(.005,.99),method='bounded')
    b=r.x;u,k=solve(b)
    return u,b,k,threshold(c,w,b,alpha)
if __name__=='__main__':
 for m in ['goedel','deepseek']:
    for a,b,d in [(1,1,1),(.8,2,1),(.9,1.6,1),(1,1.6,1),(.9,2,1),(1,.7,.7),(1,.5,.5),(1,.5,1),(1,1,.5),(1.05,.6,.7)]:
        w=[1,1,a,b,0,0,d,1,1]
        print(m,a,b,d,np.round(best(m,w)[:3],6))
