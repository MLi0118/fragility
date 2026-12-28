"""Depth-16 expansion. Exact integer validation after optimization."""
from shape import *
from protocol import read
from report import records
from protocol import attainable,population
m,M=17,36
def fit():
    # Pilot counts, complete triggered cases with unique totals.
    pool=population('dm');sample=[]
    for row,(state,b,e,tape) in zip(csv.DictReader((D/'dm-results.csv').open()),records('dm')):
        if pool[int(row['statement'])]['problem_id'] in ('amc12a_2008_p25','amc12a_2020_p4'):continue
        cells=attainable(*state,b,e,tape)
        if len(cells)==1:sample.append(cells[0][1:])
    k,h,l=np.array(sample).T
    q,x,z=(k+.5)/10,(h+.5)/21,(l+.5)/10
    basis=[binom.pmf(np.arange(d+1)[:,None],d,w) for d,w in zip([m,M,m],[q,x,z])]
    mix=np.einsum('ki,hi,li,i->khl',*basis,1/(q*(1-(1-x)**4-z*x**4)))/len(q)
    mix=.75*mix+.25/mix.size
    n=3*m
    Q=np.array([[C(j,i)*C(n-j,m-i) for i in range(m+1)] for j in range(n+1)],object)
    A=np.kron(Q,Q)
    den=comb(n,m)**2
    H=csr_matrix(np.asarray(A/den,float))
    tab=np.zeros(mix.shape,dtype=int)
    for h in range(1,M+1):
        V=np.array([F(k,m)*(1-F(comb(M-h,4),comb(M,4))-F(l,m)*F(comb(h,4),comb(M,4))) for k,l in np.ndindex(m+1,m+1)],object)
        R=np.array([max(F(0),F(k*h,n*M)-F(comb(h,3),comb(M,3)),F(h*(k-l),n*M)) for k,l in np.ndindex(n+1,n+1)],object)
        sel=V>0
        c=mix[:,h,:].ravel()[sel]*V[sel].astype(float)
        sub=H[R>0][:,sel].multiply(V[sel].astype(float)[None,:])
        res=linprog(1e6*np.r_[.88*c,1.12*c],A_ub=-1000*hstack([sub,sub],format='csr'),b_ub=-1000*R[R>0].astype(float),
             bounds=(0,.5),method='highs-ds',options=dict(primal_feasibility_tolerance=1e-8))
        assert res.success,res.message
        y=np.zeros(V.shape,dtype=int)
        y[sel]=np.clip(np.ceil((res.x[:len(c)]+res.x[len(c):])*S),0,S)
        g=m*m*comb(M,4)
        G=np.array([int(u*g) for u in V],object)
        for t in range(11):
            bad=A@(G*y)<S*g*den*R
            if not bad.any():break
            idx=(A[bad]>0).any(0)&sel
            y[idx]=np.minimum(S,y[idx]+10**t)
        assert not bad.any()
        tab[:,h,:]=y.reshape(m+1,m+1)
        print(h,'LP',res.fun/1e6,'repairs',t,flush=True)
    return dict(scores=tab.flatten().tolist(),degree=[n,M,n],scale=S)
if __name__=='__main__':
    path=D/'depth16.json'
    assert not path.exists()
    path.write_text(json.dumps(fit()))
