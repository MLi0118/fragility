from pathlib import Path
from math import comb
import sys, json, numpy as np, csv
from fractions import Fraction as F
D=Path(__file__).resolve().parent
E=D.parent/'extension';O=D.parent/'overnight'
sys.path.extend([str(E),str(O)])
from scores import multi,binary
from verify_extension import v
from theory import tri_curve,power
from scipy.stats import binom
from scipy.optimize import linprog
from scipy.sparse import csr_matrix,kron,hstack
C=lambda a,b:comb(int(a),int(b)) if 0<=b<=a else 0
def read(f):return json.loads(f.read_text())
def save(f,rows):
    with f.open('w') as fp:
        w=csv.DictWriter(fp,rows[0].keys());w.writeheader();w.writerows(rows)
shape=(10,21,10)
def atoms():
    # Number of binary words on a trigger, signed midpoint and early totals.
    g=np.zeros(shape,dtype=np.int64);p=np.zeros_like(g);e=np.zeros_like(g);w=np.zeros_like(g)
    for k,h,l in np.ndindex(shape):
        w[k,h,l]=C(9,k)*C(20,h)*C(9,l)
        g[k,h,l]=C(8,k-1)*((C(20,h)-C(16,h))*C(9,l)-C(16,h-4)*C(8,l-1))
        ref=C(8,k-1)*C(19,h-1)*C(9,l)
        p[k,h,l]=ref-C(9,k)*C(17,h-3)*C(9,l)
        e[k,h,l]=ref-C(9,k)*C(19,h-1)*C(8,l-1)
    return g,p,e,w
G,P,B,W=atoms()
V=G/W
BASE=np.maximum(0,np.maximum(P,B))/np.maximum(1,G)
S=10**8
def lift(n,d,integer):
    a=np.array([[C(d-n,j-i) for i in range(n+1)] for j in range(d+1)],object if integer else float)
    if integer:return a
    return csr_matrix(a*np.array([C(n,i) for i in range(n+1)])[None,:]/np.array([float(C(d,j)) for j in range(d+1)])[:,None])
def up(x,dims):
    for ax,d in enumerate(dims):
        m=np.moveaxis(x,ax,0)
        u=lift(m.shape[0]-1,d,True)
        x=np.moveaxis((u@m.reshape(len(m),-1)).reshape(d+1,*m.shape[1:]),0,ax)
    return x
def exact(tab):
    s=tab['scale'];dims=tab['degree']
    y=np.array(tab['scores'],object).reshape(shape)
    assert all(type(r) is int and 0<=r<=s for r in y.flat)
    a=up(y*G,dims)
    return a-np.maximum(up(s*P.astype(object),dims),up(s*B.astype(object),dims))
def hist(tag):
    r=list(csv.DictReader((E/(tag+'-scores.csv')).open()))
    return np.array([[int(z[a]) for a in ['K','H','L']] for z in r if z['L']])
def planning(data):
    k,h,l=data.T
    # Smoothed future failure laws, conditional-on-trigger reweighting
    q=(k+.5)/10;x=(h+.5)/21;z=(l+.5)/10
    f=[binom.pmf(np.arange(n+1)[:,None],n,a) for a,n in zip([q,x,z],[9,20,9])]
    return np.einsum('kr,hr,lr,r->khl',*f,1/(q*(1-(1-x)**4-z*x**4)))/len(q)
def fit(dims=(18,40,18),penalty=.12):
    # Strictly historical. Include a diffuse marginal mixture.
    weights=(.4*planning(hist('external'))+.4*planning(hist('goedel'))+.2/np.prod(shape))*V
    mat=[lift(n-1,j,False) for n,j in zip(shape,dims)]
    A=kron(mat[0],kron(mat[1],mat[2],format='csr'),format='csr')
    b=np.maximum(A@(P/W).ravel(),A@(B/W).ravel())
    sel=(G>0).ravel()
    A=A[b>0,:][:,sel].multiply(V.ravel()[sel][None,:]).tocsr()
    y0=(BASE.ravel()[sel]).copy()
    b=b[b>0]
    A.eliminate_zeros()
    print('LP',A.shape,A.nnz,flush=True)
    # Separate the score into segments [0,1/2] and [1/2,1].
    c=weights.ravel()[sel]
    objective=np.r_[c*(1-penalty),c*(1+penalty)]
    # Cutting-plane loop at the elevated degree to keep the matrix compact.
    choose=np.zeros(len(b),bool)
    xp=np.zeros_like(c)
    for j in range(120):
        miss=b-A@xp
        worst=np.flatnonzero((miss>2e-10)&~choose)
        if len(worst)==0:break
        ix=worst[np.argsort(-miss[worst])[:500]]
        choose[ix]=True
        sub=A[choose,:]
        res=linprog(objective*1e5,A_ub=-100*hstack([sub,sub],format='csr'),b_ub=-100*b[choose],bounds=(0,.5),
          method='highs-ds',options=dict(primal_feasibility_tolerance=1e-8))
        assert res.success,res.message
        xp=res.x[:len(c)]+res.x[len(c):]
        print(j,choose.sum(),len(worst),float(miss.max()),float(c@xp),flush=True)
    y=np.zeros(G.size,dtype=int)
    y[sel]=np.clip(np.ceil(xp*S),0,S)
    for r in range(10):
        tab=dict(degree=list(dims),scale=S,penalty=penalty,scores=y.tolist())
        d=exact(tab)
        bad=np.where(d.ravel()<0)[0]
        if not len(bad):break
        print('repair',len(bad),flush=True)
        ids=np.flatnonzero(np.asarray((kron(mat[0],kron(mat[1],mat[2],format='csr'),format='csr')[bad]>0).sum(axis=0)).ravel())
        y[ids]=np.minimum(S,y[ids]+10**r)
    assert d.min()>=0
    print('checks',d.size,(d==0).sum(),'expected',float(c@y0),float(c@(y[sel]/S)),flush=True)
    return tab
if __name__=='__main__':
    dims=tuple(map(int,sys.argv[1:4]))
    tab=fit(dims)
    (D/('joint-'+str(dims)+'.json')).write_text(json.dumps(tab))
