from worlds import *
from scipy.stats import binom,nbinom
from scipy.special import gammaln,comb,bdtr
from scipy.optimize import linprog
from functools import lru_cache
import ctypes as ct
cuts=np.array([0,100,200,333,450,550,650,750,850,930,1000],np.int32)
def trials(name,n,B,K,L,seed,reps=2000,err=0.,depth=1000000,cs=cuts):
    lib=ct.CDLL(str(D/'trial.so'))
    run=lib.simulate
    p,i=ct.c_void_p,ct.c_int
    run.argtypes=[ct.c_uint64,i,i,p,p,p,i,i,i,i,i,p,i,ct.c_double,p];run.restype=None
    vals=[np.ascontiguousarray(v,dtype=np.float64) for v in worlds[name]]
    assert abs(sum(vals[0])-1)<1e-10 and cs.dtype==np.int32 and cs[-1]==1000 and (np.diff(cs)>0).all()
    out=np.zeros((reps,len(cs)+3),np.int32)
    run(seed,reps,len(vals[0]),*[v.ctypes.data for v in vals],n,B,K,L,len(cs),cs.ctypes.data,depth,err,out.ctypes.data)
    return out
def nmin(j):return int(nbinom.ppf(.95,j+1,.04))+j+1
def replay(a,B,j):
    return (a[:,2]<=B*2)&(a[:,0]-a[:,-1]<=j)
@lru_cache(None)
def kernels(s):
    # Given s, j guaranteed coarse flags, j of the s are candidate clears.
    # Among m uniform survivors, counts of candidates follow hypergeometric.
    # Surviving to the last level fails with conditional prob .96 per candidate.
    J=np.arange(s+1)[:,None]
    opts=[];cols=[];seen=set()
    for idx,f in enumerate(cuts):
        m=int(s*f//1000)
        if m in seen:continue
        seen.add(m)
        if m==0:
            opts.append((idx,0,0));cols.append(np.ones((s+1,1)));continue
        k=np.arange(m+1)
        h=comb(J,k)*comb(s-J,m-k)/comb(s,m)
        p=h@binom.sf(k[None,:-1],k[:,None],.96)
        cols.append(p);opts.extend((idx,m,t) for t in range(1,m+1))
    C=np.column_stack(cols)
    assert len(opts)==C.shape[1]
    assert np.allclose(C[:,-s:] if s else 0,binom.sf(np.arange(s),J,.96) if s else 0)
    return np.array(opts),C
def lp(n,B,a,mode='conditional',alpha=.04999,full_only=False):
    # Optimize a componentwise monotone-in-clears test, allowing randomization.
    smax=int(min(a[:,0].max(),170))
    valid=a[:,2]<=2*B
    count=np.bincount(a[valid,0],minlength=smax+1)
    rows=[];scores=[];ss=[];options=[]
    for s in np.flatnonzero(count[:smax+1]):
        s=int(s)
        v=a[valid&(a[:,0]==s),3:]
        opts,C=kernels(s)
        J=np.arange(s+1)
        T=binom.pmf(s-J,n-J,.04)[:,None]*C
        vc=np.array([np.bincount(v[:,idx],minlength=s+1)[::-1].cumsum()[::-1] for idx in range(len(cuts))])
        u=vc[opts[:,0],opts[:,2]]
        if full_only: u[(opts[:,1]>0) & (opts[:,1]<s)]=0
        keep=np.flatnonzero(u>0)
        # Equal observed benefit and no larger null cost by requesting more clears.
        keep=keep[np.r_[(opts[keep[1:],0]!=opts[keep[:-1],0])|(u[keep[1:]]!=u[keep[:-1]]),True]]
        scores.extend(u[keep]);rows.append(np.pad(T[:,keep],((0,smax-s),(0,0))))
        ss.extend([s]*len(keep));options.extend(opts[keep].tolist())
    if not rows:return {},0
    T=np.column_stack(rows)
    if mode=='smooth':
        # Subdivision of Bernstein coefficients only in the low-z region.
        J=np.arange(smax+1)
        a0=min(.98,1.2*(smax+1)/n)
        L=binom.pmf(J[None,:],J[:,None],a0)
        R=binom.pmf(J[None,:]-J[:,None],n-J[:,None],a0)
        # Left coefficients need all n+1 rows.
        L=binom.pmf(J[None,:],np.arange(n+1)[:,None],a0)
        T=np.vstack([L,R])@T
    A=np.vstack([T,(np.unique(ss)[:,None]==np.array(ss)[None,:])])
    b=np.r_[np.full(len(T),alpha),np.ones(A.shape[0]-len(T))]
    r=linprog(-np.array(scores,dtype=float),A_ub=A,b_ub=b,bounds=(0,None),method='highs',options={'primal_feasibility_tolerance':1e-8})
    assert r.success,r.message
    rule={}
    for i in np.flatnonzero(r.x>1e-9):
        rule.setdefault(str(ss[i]),[]).append([*options[i],float(np.floor(1e8*r.x[i])/1e8)])
    return rule,-r.fun/len(a)
def evaluate(a,B,rule):
    # Rao-Blackwell over the decision coin. Missing verdicts in the
    # coarse survey are handled by worst completion with the same coin.
    out=np.zeros(len(a))
    for s,opts in rule.items():
        s=int(s)
        ii=np.flatnonzero((a[:,2]<=2*B)&(a[:,0]==s)&(a[:,1]==0))
        if not len(ii):continue
        for idx,m,c,p in opts:out[ii]+=p*(a[ii,idx+3]>=c)
    # Safe lower envelope. Require all possible choices of s to pass
    # on the same coin, with inspected prefix limited to smallest m.
    for i in np.flatnonzero((a[:,1]>0)&(a[:,2]<=2*B)):
        s,u=a[i,:2]
        lists=[rule.get(str(t),[]) for t in range(s-u,s+1)]
        if any(not v for v in lists):continue
        ends=[np.cumsum([o[-1] for o in v]) for v in lists]
        last=0.
        for t in sorted(set(np.concatenate(ends))):
            if t>min(v[-1] for v in ends):break
            act=[v[np.searchsorted(e,t)] for v,e in zip(lists,ends)]
            m=min(o[1] for o in act);c=max(o[2] for o in act)
            ix=np.flatnonzero(s*cuts//1000<=m)[-1]
            if a[i,ix+3]>=c:out[i]+=t-last
            last=t
    return out
if __name__=='__main__':
    for name,B,j in [('P',1650,14),('Q',1650,14),('R',1650,14),('deepseek-0',3000,18),('tie0.01',3000,18)]:
        n=nmin(j)
        for K,L in [(1,0),(3,6),(4,16)]:
            a=trials(name,n,B,K,L,2587,4000)
            rule,r=lp(n,B,a)
            b=trials(name,n,B,K,L,66817,5000)
            print(name,n,K,L,'base',replay(b,B,j).mean(),'train',round(r,3),'test',round(evaluate(b,B,rule).mean(),3),flush=True)
