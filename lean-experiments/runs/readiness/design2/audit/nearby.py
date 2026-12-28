"""Adverse workload construction for depth-capped power. LP is only a search."""
from counterexamples import *
from scipy.optimize import linprog
from scipy.special import rel_entr,bdtrc
def rates(x,q,t,L):
    u=x*(1-x)
    p=q*(1-x*x);d=x*x*(1-q)
    s=p+d
    r=np.divide(d,s,where=s>0,out=np.zeros_like(d))
    # Number of non-ties by L is binomial. First return on jump 2i+1.
    cum=np.zeros_like(x)
    for i in range((L+1)//2):
        cum+=float(comb(2*i,i)//(i+1))*r*(r*(1-r))**i*bdtrc(2*i,L,np.minimum(s,1))
    return np.array([(1-x)**2*(1-t),x**3*(1-t),2*u*(1-q),x*u*(1-q),1.5*u*q,
        1.5*x*u*q,.5*(1-x)*u*q,t*(1-x),t*x,x*np.maximum(0,q-x*x),x*p,2*x*p*(1-cum)])
def mat(pts,L):
    a,x,y,t,v=pts.T
    x=x*(1-t);y=y*(1-v)+v
    q=a*x+(1-a)*y
    return a*rates(x,q,t,L)+(1-a)*rates(y,q,v,L)
def main(name,L,n,j,b):
    fit=fits[name+'-0']['mle']
    p0=np.array(fit['pts'],float)
    w0=np.asarray(fit['weights'],float)
    y=mat(p0,L)@w0
    assert np.max(abs(y[:10]-np.array(fit['m'],float)))<1e-10
    pts=[list(row) for row in p0]
    grid=np.unique(np.r_[np.arange(1,50)/50,np.linspace(.95,.999,30),np.linspace(.001,.05,20)])
    for x in grid:
        for a in np.r_[grid[::3],x,1-x,0]:
            for t in (0,1):
                pts.extend([[a,0,x,t,0],[a,x,1,0,t]])
    pts=np.array(pts)
    A=mat(pts,L)
    c=np.array(fit['c'])
    rows=[];picked={}
    for tol in [0,.025,.1,.25,.5]:
        tolvec=tol*np.sqrt(y[:9]*(1-y[:9])/sum(c))
        res=linprog(-A[-1],np.r_[A[:9],-A[:9]],np.r_[y[:9]+tolvec,tolvec-y[:9]],
                    np.vstack([np.ones(len(pts)),A[9:11]]),[1,*y[9:11]],
                    options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
        if not res.success:print(res.message);continue
        keep=res.x>1e-11
        P=pts[keep];weights=res.x[keep];weights/=weights.sum()
        pred=mat(P,L)@weights
        llr=c@np.log(pred[:9]/y[:9])
        law=[tuple(map(float,r)) for r in population([[F(str(x)) for x in row] for row in P],list(map(lambda x:F(str(x)),weights)))]
        assert abs(pred[-1]-rate(law,L))<1e-9
        assert max(abs(pred[9:11]-y[9:11]))<1e-8
        val=sim(law,n,j,b,L,0.,8000,179201+int(100*tol)+n)
        row=dict(name=name,tol=tol,max_diff=max(abs(pred[:9]-y[:9])),relative_likelihood=np.exp(llr),
                 gain=pred[9],pi=pred[10],retained=pred[-1],infinite_B_ceiling=binom.cdf(j,n,pred[-1]),p=val)
        print(row,flush=True);rows.append(row)
        picked[str(tol)]=dict(pts=P.tolist(),weights=weights.tolist(),cells=pred.tolist(),ref=y.tolist())
    save(name+'-adverse.csv',rows)
    Path(name+'-adverse.json').write_text(json.dumps(picked,indent=1))
if __name__=='__main__':
    main('goedel',32,544,14,1650)
    main('deepseek',128,663,18,3000)
