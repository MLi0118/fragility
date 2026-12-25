"""Predict which of two equally charged fallback actions will succeed.
One fit using the earlier 3C cohort, then unchanged predictions out of sample.
"""
from score import *
from sklearn.linear_model import Ridge,LogisticRegression
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import StandardScaler
from scipy.sparse import hstack,csr_matrix
import re
def dataset(stream):
    for q in stream:
        r=record(q)
        if r['raw']:continue
        s=q['s'].split(q['pid'],1)[1].strip()
        b=proposal(q['b']).split('all_goals (solve |')[0] if r['has_prefix'] else ''
        b=re.sub(r'--[^\n]*','',b)
        z=re.findall(r'\w+|[^\s\w]',s)
        r['statement_only']=(s,[len(z),len(set(z)),*[s.count(t) for t in (':','=', '→','∑','∃','∀','ℝ','ℕ','^','≤','≥','Finset')]])
        r['prefix_features']=(s+'\n'+b,r['statement_only'][1]+[len(b),r['n'],int(r['stopped']),r['has_prefix'],*[b.count(t) for t in ('have','intro','exact','simp','rw','norm_num','linarith','ring','\n')]])
        yield r
def fit(train,target,variant):
    x,y=zip(*(r[variant] for r in train))
    tx,ty=zip(*(r[variant] for r in target))
    vec=TfidfVectorizer(analyzer='char',ngram_range=(2,4),min_df=3,sublinear_tf=True)
    sc=StandardScaler()
    X=hstack([csr_matrix(sc.fit_transform(y)),3*vec.fit_transform(x)]).tocsr()
    Xt=hstack([csr_matrix(np.clip(sc.transform(ty),-6,6)),3*vec.transform(tx)]).tocsr()
    vals=np.array([r['prefix'] for r in train])
    root=np.array([r['root'] for r in train])
    p=LogisticRegression(C=.15,max_iter=1000).fit(X,vals).predict_proba(Xt)[:,1]
    diff=Ridge(alpha=50,solver='lsqr').fit(X,vals-root).predict(Xt)
    return p,diff
def main():
    z=list(dataset(archived()))
    train=[r for r in z if r['model']=='3c' and r['cap']!=1536]
    target=[r for r in z if r['model']!='3c']+list(dataset(fresh()))
    assert {r['pid'] for r in train}.isdisjoint({r['pid'] for r in target})
    print('Training failed prefixes',len(train),'positive differences',sum(r['advantage']==1 for r in train),'negative',sum(r['advantage']==-1 for r in train))
    for var in ['statement_only','prefix_features']:
        for r,p,diff in zip(target,*fit(train,target,var)):
            r[var+'_p']=p
            r[var+'_d']=diff
            r[var+'_route']=r['prefix'] if diff>0 else r['root']
    out=[];quota=[]
    for m,t,origin in sorted({(r['model'],r['cap'],'fresh' if 'prompt' in r else 'archive') for r in target}):
        sel=[r for r in target if r['model']==m and r['cap']==t and ('prompt' in r)==(origin=='fresh')]
        pids=sorted({r['pid'] for r in sel})
        def v(k):return np.array([r[k] for r in sel])
        def grouped(x):
            return np.array([x[v('pid')==pid].sum() for pid in pids])/(1 if origin=='fresh' else 2)
        for var in ['statement_only','prefix_features']:
            for ref in ['prefix','root']:
                a=v(var+'_route')
                out.append(dict(origin=origin,model=m,t=t,var=var,ref=ref,cases=len(sel),count=a.sum(),
                    ref_count=v(ref).sum(),oracle=v('possible').sum(),**test(grouped(a),grouped(v(ref)))))
            for frac in [.25,.5]:
                amount=round(len(sel)*frac)
                for obj in ['p','d']:
                    scores=v(var+'_'+obj)
                    # p allocates paid calls to otherwise failed raw proofs.
                    # d allocates prefix calls instead of an equal number of root checks.
                    order=np.lexsort(([sha(r['pid']+str(r['idx'])) for r in sel],-scores))
                    gain=v('prefix') if obj=='p' else v('advantage')
                    quota.append(dict(origin=origin,model=m,t=t,var=var,objective=obj,share=frac,calls=amount,
                        cases=len(sel),gain=gain[order[:amount]].sum(),random=gain.mean()*amount,oracle=np.sort(gain)[::-1][:amount].sum()))
    export('routing',holm(out));export('allocation',quota)
    export('predictions',[{k:v for k,v in r.items() if k not in ('statement_only','prefix_features')} for r in target])
if __name__=='__main__':main()
