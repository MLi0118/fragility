from collections import defaultdict,Counter
import numpy as np
from functools import lru_cache
from harvest import load,csvout,OUT,config
from metrics import corpus,stats,audit
from rank import run

@lru_cache(36)
def weights(n):
    return np.random.default_rng(7321).multinomial(n,np.full(n,1/n),size=4000).astype(float)/n

@lru_cache(64)
def signs(n):
    if n<=16:
        return (((np.arange(2**n)[:,None]>>np.arange(n))&1)*2.-1)
    return np.random.default_rng(21119).integers(0,2,(32768,n),dtype=np.int8)*2-1

def test(delta):
    d=np.asarray(delta,float).copy()
    d[abs(d)<1e-10]=0
    if not len(d):return dict(delta=None,lo=None,hi=None,p=None,nonzero=0)
    lo,hi=np.percentile(weights(len(d))@d,[2.5,97.5])
    x=d[d!=0]
    p=1.
    if len(x):
        s=signs(len(x))
        hit=(abs(s@x)>=abs(x.sum())-1e-10).sum()
        pad=int(len(x)>16)
        p=(hit+pad)/(len(s)+pad)
    return dict(delta=float(d.mean()),lo=float(lo),hi=float(hi),p=float(p),nonzero=len(x))

def holm(rows):
    a=[r for r in rows if r.get('p') is not None]
    bound=0
    for i,r in enumerate(sorted(a,key=lambda x:x["p"])):
        bound=max(bound,min(1,r["p"]*(len(a)-i)))
        r['p_holm']=bound

def rarity(z):
    if not len(z):return None
    return float(np.mean(z))

def describe(x,which):
    if which=='permuted':
        v=np.array(x).reshape(-1,2).sum(0)
        return dict(n=v[1],mean=v[0]/v[1] if v[1] else None,numerator=v[0])
    return stats(x)

def core(name,per,rows):
    for key in ('tfidf','jaccard','edit','bigram','open1','open2','skeleton','norm','raw'):
        arr=[]
        for pid,q,data in per:
            ff,fp=[stats(data[k,key])['mean'] for k in ('FF','FP')]
            if None in (ff,fp):continue
            rows.append(dict(corpus=name,pid=pid,metric=key,FF=ff,FP=fp,difference=fp-ff))
            arr.append([ff,fp])
        z=np.array(arr).reshape(-1,2)
        yield dict(corpus=name,metric=key,n=len(z),FF=rarity(z[:,0]),FP=rarity(z[:,1]),**test(z[:,1]-z[:,0]))

def ranking(name,items,out,comparisons,detail):
    for b,units in items.items():
        for pid,m,mixed,x in units:
            for key,v in x.items():
                detail.append(dict(corpus=name,pid=pid,M=m,mixed=mixed,B=b,policy=key,
                                   solved=v[0],calls=v[1],tokens=v[2],lean=v[3]))
        for subset in ('all','mixed'):
            z=[u for u in units if subset=='all' or u[2]]
            base=dict(corpus=name,B=b,scope=subset,n=len(z))
            for key in units[0][3]:
                if not z:
                    out.append(dict(base,policy=key,reason="no mixed problems"))
                    continue
                arr=np.array([u[3][key] for u in z])
                wins,calls,tokens,lean=arr.sum(0)
                diff=test(arr[:,0]-np.array([u[3]['random'][0] for u in z]))
                out.append(dict(base,policy=key,solves=wins,rate=wins/len(z),
                    calls_per_solve=calls/wins if wins else None,tokens_per_solve=tokens/wins if wins else None,
                    lean_contacts_per_solve=lean/wins if wins else None,mean_calls=calls/len(z),
                    mean_tokens=tokens/len(z),**diff))
                if not (key.startswith('far_') or 'mmr' in key or 'shared' in key):continue
                for ref in ('random','norm_dedup','skeleton_dedup','short','long','value','proxy'):
                    if ref not in units[0][3]:continue
                    comparisons.append(dict(base,policy=key,reference=ref,**test(
                        arr[:,0]-np.array([u[3][ref][0] for u in z]))))
            if "value" not in units[0][3]:
                out.append(dict(base,policy='value and value MMR',reason="N/A, no logged per-draw confidence"))

def main():
    pools=load()
    pairs=[];perprob=[];tests=[];details=[];core_unit=[];ranks=[];comp=[];trials=[]
    for c,groups in pools.items():
        print(c,flush=True)
        per=[];merged=defaultdict(list);bybudget=defaultdict(list)
        for pid,q in corpus(groups):
            data=audit(q)
            per.append((pid,q,data))
            for (part,key),x in data.items():
                merged[part,key].extend(x)
                perprob.append(dict(corpus=c,pid=pid,M=q.m,split=part,metric=key,**describe(x,part)))
            for i,d in enumerate(groups[pid]):
                trials.append(dict(corpus=c,pid=pid,index=i,source=d['source'],tokens=d['n'],
                     status=d['status'],passed=d['ok'],value=d['value'],proxy=q.proxy[i],
                     heads=' '.join(q.h[i]),has_code=bool(q.lex[i])))
            for b,x in run(q).items():
                bybudget[b].append((pid,q.m,0<q.y.sum()<q.m,x))
        if not per:continue
        for (part,key),x in merged.items():
            pairs.append(dict(corpus=c,split=part,metric=key,**describe(x,part)))
        tests.extend(core(c,per,core_unit))
        ranking(c,bybudget,ranks,comp,details)
    # Global within-table adjustments, conservatively including overlapping views.
    holm(tests)
    holm([r for r in ranks if r['policy'] not in ('random','passM')])
    holm(comp)
    for name,rows in [('attempts',trials),('repetition',pairs),('repetition_problem',perprob),
                      ('core',tests),('core_problem',core_unit),('policies',ranks),
                      ('pairwise',comp),('policy_problem',details)]:
        csvout(name,rows)

if __name__=='__main__':main()
