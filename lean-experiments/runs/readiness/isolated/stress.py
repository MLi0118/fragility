"""Extremal coherent workloads on a finite failure-probability grid, plus power."""
from protocol import *
import numpy as np
from scipy.stats import binom
from theory import power
from shape import V,BASE
import csv
def matrix(y):return np.array(y['scores']).reshape(10,21,10)/y['scale']
def at_mean(f,m):
    # f rows index conditioning values, m[r] is required conditional mean as a grid index.
    # Max over every support pair straddling the mean including a Dirac.
    n=f.shape[-1]
    result=[];laws=[]
    for y,i in zip(f,m):
        L=np.arange(i+1)[:,None];H=np.arange(i,n)[None,:]
        w=(H-i)/np.maximum(1,H-L)
        u=w*y[:i+1,None]+(1-w)*y[None,i:]
        a,b=np.unravel_index(u.argmax(),u.shape)
        laws.append([(int(a),float(w[a,b])),(int(i+b),float(1-w[a,b]))]);result.append(u[a,b])
    return np.array(result),laws
def extremal(y):
    n=y.shape[0];ans=[]
    for i,f in enumerate(y):
        best,s=at_mean(f,np.arange(n))
        v,e=at_mean(best[None,:],[i])
        ans.append((float(v[0]),[(i,j,k,w*p) for j,w in e[0] for k,p in s[j] if w*p>0]))
    return max(ans)
def run(d=40):
    a=np.linspace(0,1,d+1)
    prob=lambda m:binom.pmf(np.arange(m+1)[None,:],m,a[:,None])
    def ev(y):return np.einsum('qk,xh,zl,khl->qzx',prob(9),prob(20),prob(9),V*y,optimize=True)
    q,z,x=np.meshgrid(a,a,a,indexing='ij')
    gain=x*np.maximum(0,q-np.minimum(x**2,z))
    tables={'closed':BASE,'wide':matrix(T['wide']),'degree54':matrix(read(D/'sliced-6.json'))}
    for f in sorted(D.glob('joint-*.json')):tables['joint']=matrix(read(f))
    maps={name:ev(y) for name,y in tables.items()}
    for name,y in maps.items():
        assert (y>=gain-1e-12).all()
        print('max bias',name,extremal(y-gain))
    examples={}
    for label,y in [('loss',maps['wide']-maps['closed']),('win',maps['closed']-maps['wide']),('bias',maps['wide']-gain)]:
        val,law=extremal(y)
        print(label,val,law);examples[label]=law
    # Exact counterexample at floating search support, using combinatorial weights.
    for name in ['win','loss']:
        larger,smaller=('wide','closed') if name=='loss' else ('closed','wide')
        law=examples[name];r=law[0][0];assert all(i==r for i,j,k,w in law)
        weights=[F(w).limit_denominator(d*d) for i,j,k,w in law]
        assert sum(weights)==1 and sum(j*t for (i,j,k,w),t in zip(law,weights))==r
        for z0 in set(j for _,j,_,_ in law):
            assert sum((k-j)*t for (i,j,k,w),t in zip(law,weights) if j==z0)==0
        from scores import multi
        from verify_extension import v
        def pm(i,n):
            return [F(math.comb(n,u)*i**u*(d-i)**(n-u),d**n) for u in range(n+1)]
        ans=F(0)
        for (i,j,k,w),t in zip(law,weights):
            pk,ph,pl=pm(i,9),pm(k,20),pm(j,9)
            for b,h,e in np.ndindex(10,21,10):
                b,h,e=int(b),int(h),int(e)
                diff=F(unit('wide',b,h,e),10**8)-multi(b,h,e)
                ans+=t*pk[b]*ph[h]*pl[e]*v(9,20,b,h,e)*diff
        print(name,'exact wide minus closed',ans,float(ans))
        assert (ans>0)==(name=='loss')
    examples.update(easy=[(20,20,20,1)],hard=[(38,38,38,1)],late=[(32,32,16,1/3),(32,32,40,2/3)],
        early=[(36,8,0,.1),(36,8,40,.025),(36,40,40,.875)],null=[(20,20,0,.5),(20,20,40,.5)])
    rows=[]
    for name,law in examples.items():
        def avg(y):return float(sum(w*y[i,j,k] for i,j,k,w in law))
        assert abs(avg(z-q))<1e-10 and all(abs(sum(w*(k-j) for i,j,k,w in law if j==r))<1e-10 for r in range(d+1))
        # Add deterministic failures to scale positive gains to 1pp when possible.
        mass=min(1,.01/max(1e-12,avg(gain)))
        for method,table in tables.items():
            proxy=mass*avg(maps[method])
            one=mass*avg(ev(np.maximum(0,2*table-1)));half=2*(proxy-one)
            p=power(3840,20,9,1169,one,half)
            rows.append(dict(workload=name,method=method,mixture=mass,gain_pp=100*mass*avg(gain),proxy_pp=proxy*100,power=p))
    with (D/'stress.csv').open('w') as f:
        w=csv.DictWriter(f,rows[0].keys());w.writeheader();w.writerows(rows)
if __name__=='__main__':
    import math
    run()
