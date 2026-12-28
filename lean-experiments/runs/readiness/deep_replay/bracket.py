"""Finite-depth signed lower proxy and permutation upper proxy."""
from analyze import *
from scipy.optimize import brentq
from scipy.stats import nbinom
def lower_pair(n,k,b):
    odds=(n-k)*b/((k+1)*(n-b+1))
    return float(k>b)-odds*float(k+1>b-1)
def lower(n,k,h):
    b=np.arange(n+1)
    single=h-2*b
    prob=comb(n,b)*comb(n-b,single)*2.**single/comb(2*n,h)
    return float(prob@np.array([lower_pair(n,k,j) for j in range(n+1)]))
def check_bounds(n=16):
    k=np.arange(n+1);b=np.arange(n+1)
    L=np.array([[lower_pair(n,i,j) for j in b] for i in k])
    U=np.array([[survival(n,i,h) for h in range(2*n+1)] for i in k])
    L2=np.array([[lower(n,i,h) for h in range(2*n+1)] for i in k])
    assert L.min()>=-1 and L.max()<=1 and np.max(L2-U)<1e-9
    for q,x in itertools.product(np.linspace(0,1,21),repeat=2):
        p=q*(1-x*x);d=(1-q)*x*x
        pk=binom.pmf(k,n,q);pb=binom.pmf(b,n,x*x)
        ph=binom.pmf(np.arange(2*n+1),2*n,x)
        assert abs(pk@L@pb-pk@L2@ph)<1e-10
        val=p*pk@L@pb
        assert abs(val-(p-d)*(pk@(k[:,None]>b)@pb))<1e-10
        assert val<=max(0,p-d)+1e-10 and max(0,p-d)<=p*(pk@U@ph)+1e-10
    print('grid checks passed',n)
def summarize(m):
    n,prior,cases=load(m)
    rows=[]
    for i,ls in cases.items():
        y=np.array([triple(c) for c in ls[:16]])
        u=np.sum(y<0)
        k=int(np.sum(y[:,0]==1));h=int(np.sum(y[:,1:]==1))
        vals=[(lower(16,f,a),survival(16,f,a)) for f in range(k,k+1+np.sum(y[:,0]<0)) for a in range(h,h+1+np.sum(y[:,1:]<0))]
        rows.append(dict(index=i,missing=u,low_min=min(x for x,z in vals),low_max=max(x for x,z in vals),high_min=min(z for x,z in vals),high_max=max(z for x,z in vals)))
    save(D/f'{m}-bracket.csv',rows)
    lost=17-len(cases)
    # Worst possible value of the signed statistic on an unobserved true gate is -1.
    L=(sum(r['low_min'] for r in rows)-lost)/(1.5*n)
    U=(sum(r['high_max'] for r in rows)+lost)/(1.5*n)
    print('unresolved retained (signed lower counts -1)',m,L,U)
    print('resolved-only estimate, dividing by original n',sum(r['low_min'] for r in rows)/(1.5*n),sum(r['high_max'] for r in rows)/(1.5*n))
    N,j=(544,14) if m=='goedel' else (663,18)
    hcrit=brentq(lambda h:binom.cdf(j,N,h)-.8,0,1)
    print('power .8 if gain below',hcrit/2,'need clearance',1-hcrit/(2*17/(1.5*n)))
    print('depth16 scenario',binom.cdf(j,N,2*U))
    print('scaled historical rate',17/(1.5*n))
if __name__=='__main__':
    for n in [1,2,4,8,16]:check_bounds(n)
    for m in sys.argv[1:]:summarize(m)
