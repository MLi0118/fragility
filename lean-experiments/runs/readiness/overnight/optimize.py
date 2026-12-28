"""Optimize a nonnegative test score. Exact integer verification is independent of HiGHS."""
from data import *
from scipy.optimize import linprog
from scipy.sparse import csr_matrix,hstack,eye,vstack,kron
from scipy.special import comb as bc
from math import lcm
SCALE=10**7
def old(name='deepseek',smooth=.5):
    rows=list(csv.DictReader(open(D.parent/'deep_replay'/f'{name}-flags.csv')))
    x=np.array([(32-int(d['ending_successes'])+smooth)/(32+2*smooth) for d in rows])
    q=np.array([(16-int(d['fresh_successes'])+smooth)/(16+2*smooth) for d in rows])
    return x,q
def law(t,x,q):
    # Expected mass of future complete totals per unit double-gate probability.
    m=t+1;M=2*t+4
    p=binom.pmf(np.arange(m+1)[:,None],m,q)
    r=binom.pmf(np.arange(M+1)[:,None],M,x)
    return (p/(2*x*q*(1-x*x)))@r.T/len(x)
def mixed_law(t):
    x,q=np.meshgrid(np.linspace(.025,.975,21),np.linspace(.025,.975,21))
    return .60*law(t,*old())+.20*law(t,*old('goedel'))+.20*law(t,x.ravel(),q.ravel())
def elevate(m,n):
    # Rows: conditional counts among m given population totals over n.
    j=np.arange(n+1)[:,None];k=np.arange(m+1)
    return bc(j,k)*bc(n-j,m-k)/float(comb(n,m))
def basis(t,mode):
    m=t+1;M=2*t+4
    f=[coeff(t,k,h) for k,h in np.ndindex(m+1,M+1)]
    return [v[0] for v in f],[v[1 if mode=='all' else 2] for v in f]
def fit(t,mode='thin',r=4,trade=0.18):
    # r is the elevation factor in each variable. Penalize extra second moment of adjacent rounding.
    m=t+1;M=2*t+4
    d,v=basis(t,mode)
    full=mixed_law(t).ravel()
    ids=[i for i in range(len(d)) if v[i]]
    P=np.array([float(v[i]) for i in ids])
    weights=full[ids]*P
    A=kron(csr_matrix(elevate(m,r*m)),csr_matrix(elevate(M,r*M)),format='csr')
    rhs=A@np.array(d,float)
    keep=rhs>0
    A=A[keep,:][:,ids]@csr_matrix(np.diag(P))
    rhs=np.maximum(0,A@np.ones_like(P)-rhs[keep])
    # split two half intervals of the score; cost is convex piecewise linear.
    cost=np.r_[weights*(1-trade),weights*(1+trade)]
    A=hstack([A,A],format='csr')
    res=linprog(-cost*1e4,A_ub=A*1e3,b_ub=rhs*1e3,bounds=(0,.5),method='highs',options={'primal_feasibility_tolerance':1e-8})
    assert res.success,res.message
    sol=np.zeros(len(d),dtype=int)
    sol[ids]=np.minimum(SCALE,np.ceil((1-res.x[:len(ids)]-res.x[len(ids):])*SCALE).astype(int))
    # Repair a rare numerical violation by raising affected coefficients, never changing data.
    sol=np.clip(sol,0,SCALE)
    for rep in range(6):
        tab=dict(t=t,r=r,mode=mode,scale=SCALE,trade=trade,values=sol.tolist())
        bad=verify(tab)
        if not bad:break
        for j,k in bad:
            for a,b in itertools.product(range(max(0,j-(r-1)*m),min(j,m)+1),range(max(0,k-(r-1)*M),min(k,M)+1)):
                i=a*(M+1)+b
                if v[i] and sol[i]<SCALE:sol[i]=min(SCALE,sol[i]+10**rep)
    assert not bad
    return tab
import itertools
def verify(tab):
    # Multiply each elevated coefficient by C(n,m)*C(N,M) and a common score denominator.
    t=tab['t'];r=tab['r'];m=t+1;M=2*t+4
    d,v=basis(t,tab['mode'])
    z=tab['values'];scale=tab['scale']
    assert len(z)==len(v) and all(isinstance(x,int) and 0<=x<=scale for x in z)
    residual=[F(a,scale)*b-c for a,b,c in zip(z,v,d)]
    den=lcm(*(e.denominator for e in residual))
    def lift(u):
        return np.array([[C(j,k)*C(u*r-j,u-k) for k in range(u+1)] for j in range(u*r+1)],object)
    nums=np.array([int(e*den) for e in residual],object).reshape(m+1,M+1)
    check=lift(m)@nums@lift(M).T
    return [tuple(map(int,row)) for row in np.argwhere(check<0)]
def evaluate(tab,p):
    d,v=basis(tab['t'],tab['mode'])
    V=np.array(v,float)
    z=np.array(tab['values'])/tab['scale']
    w=p.ravel()*V
    nominal=p.ravel()@np.maximum(0,np.array(d,float))
    return dict(t=tab['t'],r=tab['r'],mode=tab['mode'],trade=tab['trade'],baseline=nominal,score=w@z,half=w@(2*np.minimum(z,1-z)),second=w@(z*z))
if __name__=='__main__':
    rows=[]
    for t in [2,4,8,12,16]:
        for mode in ['thin','all']:
            for trade in [0.,.18]:
                tab=fit(t,mode,4 if t<=8 else 3,trade)
                name=f'table-{t}-{mode}-{trade}.json'
                (D/name).write_text(json.dumps(tab))
                z=evaluate(tab,law(t,*old()))
                print(name,z,flush=True)
                rows.append(z)
    save('optimized.csv',rows)
