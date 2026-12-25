"""Expected solve, verification submissions, generated tokens, and Lean contacts."""
from math import comb
import numpy as np
from collections import defaultdict

BUDGETS=(1,2,4,8)
def random_base(q,b):
    m=q.m;s=int(q.y.sum());f=m-s
    p=1-comb(f,b)/comb(m,b)
    y=q.y.astype(bool)
    c=cost(q)
    costs=np.zeros(3)
    for i in range(min(b,f+1)):
        survive=comb(f,i)/comb(m,i)
        costs+=survive*(c[y].sum(0)+c[~y].sum(0)*((f-i)/max(1,f)))/(m-i)
    return np.r_[p,costs]

def cost(q):
    return np.column_stack([np.ones(q.m),q.n,q.contact])

def policies(q):
    yield 'random',None,None,None
    for k in ('norm','raw','skeleton'):yield k+'_dedup',None,None,k
    for k,v in [('short',-q.n),('long',q.n)]:
        yield k,v,None,None
    for key in ('tfidf','edit','jaccard','bigram'):
        yield 'far_'+key,None,q.sim[key],None
    for k,v in [('value',q.val),('proxy',q.proxy)]:
        if v is None:continue
        v=np.asarray(v)
        yield k,v,None,None
        for lam in (.25,.5,.75):
            # MMR maximizes value on the first turn, before any failure.
            yield f'{k}_mmr_{lam}',v*lam,q.sim['tfidf']*(1-lam),None
            yield f'{k}_shared_{lam}',v*lam,q.sim['tfidf']*(1-lam),'shared'

def eligible(q,left,used,policy):
    name,v,sim,kind=policy
    if not used and (v is None or kind=='shared'):return left
    if kind in q.eq:
        ok=~(q.eq[kind][np.ix_(left,used)]==1).any(axis=1)
        if not ok.any() and kind=='skeleton':return left
        return left[ok]
    score=np.zeros(len(left)) if v is None else v[left].copy()
    if used and sim is not None:score-=sim[np.ix_(left,used)].max(axis=1)
    return left[score>=score.max()-1e-11]

def exact(q,limit,policy):
    # Marginalize every random draw and uniform tie; only failures reach the next state.
    states={():1.}
    c=cost(q)
    result=np.zeros((limit,4))
    for step in range(limit):
        nxt=defaultdict(float)
        for used,mass in states.items():
            left=np.array([i for i in range(q.m) if i not in used])
            options=eligible(q,left,used,policy)
            if not len(options):continue
            w=mass/len(options)
            result[step,1:]+=w*c[options].sum(0)
            result[step,0]+=w*q.y[options].sum()
            if step+1<limit:
                for i in options:
                    if not q.y[i]:nxt[tuple(sorted((*used,int(i))))]+=w
        states=nxt
    return result.cumsum(0)

def large(q,limit,policy,draws=8192):
    # Only pooled historical cuts with many heterogeneous prompts need this.
    name,v,sim,kind=policy
    rng=np.random.default_rng(271828)
    c=cost(q)
    result=np.zeros((limit,4))
    for batch in range(draws//512):
        live=np.ones(512,bool)
        left=np.ones((512,q.m),bool)
        near=np.zeros_like(left,float)
        duplicate=np.zeros_like(left)
        ix=np.arange(512)
        for step in range(limit):
            ok=left.copy()
            scores=np.zeros_like(near)
            if kind in q.eq:
                ok &= ~duplicate
                if kind=='skeleton':ok[~ok.any(1)]=left[~ok.any(1)]
            elif step or kind!='shared':
                if v is not None:scores+=v
                if sim is not None:scores-=near
            scores[~ok]=-np.inf
            live &= ok.any(1)
            ties=ok & (scores>=scores.max(1)[:,None]-1e-11)
            chosen=(rng.random(ok.shape)*ties).argmax(1)
            result[step,1:]+=c[chosen[live]].sum(0)
            result[step,0]+=q.y[chosen[live]].sum()
            live &= q.y[chosen]==0
            left[ix,chosen]=False
            if sim is not None:near=np.maximum(near,sim[chosen])
            if kind in q.eq:duplicate |= q.eq[kind][chosen]==1
    result=result.cumsum(0)/draws
    if v is None or kind=='shared':
        # Stratification correction is unnecessary for solve comparisons at B=1.
        result[0]=random_base(q,1)
    return result

def run(q):
    bs=[b for b in BUDGETS if b<q.m]
    out={b:{} for b in bs}
    for policy in policies(q):
        name=policy[0]
        if name=='random':
            for b in bs:out[b][name]=random_base(q,b)
        else:
            rows=(exact if q.m<=16 else large)(q,max(bs),policy)
            for b in bs:out[b][name]=rows[b-1]
    for b in bs:
        # A static pass@M ceiling is not a budget-B policy. Also show exhaustive
        # random stop-on-success cost for reaching that ceiling.
        out[b]['passM']=random_base(q,q.m)
        for key,row in out[b].items():
            assert -1e-9<=row[0]<=out[b]['passM'][0]+1e-9
            assert row[1]<= (q.m if key=='passM' else b)+1e-8
            if q.y.sum() in (0,q.m):row[0]=float(bool(q.y.sum()))
    return out
