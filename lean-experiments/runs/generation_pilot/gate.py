"""Can we predict the value of a paid closure call on a new model or split?"""
from score import *
from replicate import collect_arm,drop
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score
from scipy.sparse import hstack,csr_matrix
import re
def fields(r):
    a=r['statement'].split(r['pid'],1)[-1]
    b=drop(r).split('all_goals (solve |')[0]
    b=re.sub('--[^\n]*','',b)
    words=re.findall(r'\w+|[^\s\w]',a)
    features=[len(words),a.count(':'),a.count('='),len(set(words)),a.count('→'),
        a.count('∀'),a.count('ℝ'),a.count('ℕ'),a.count('∃'),a.count('^'),a.count('≤')+a.count('≥'),
        a.count('∑'),a.count('Finset'),len(b),b.count('have '),b.count('intro'),b.count('rw '),
        b.count('linarith'),b.count('simp'),b.count('norm_num'),b.count('\n')]
    return features,a+'\n'+b
def run():
    info=load(['reclaim','replica'],lambda x:x.get('t'))
    out=[];detail=[]
    for model in ['3c','goedel','deepseek']:
        samples=[(m,i,r) for i in [0,1] for m,t,r in collect_arm(i) if m==model]
        X,doc=zip(*(fields(r) for m,i,r in samples))
        y=np.array([info[m,r['pid'],i]['drop'] for m,i,r in samples])
        if model=='3c':
            sc=StandardScaler().fit(X)
            tf=TfidfVectorizer(analyzer='char',ngram_range=(2,4),min_df=3,sublinear_tf=True).fit(doc)
            train={r['pid'] for m,i,r in samples}
        else:assert train.isdisjoint({r['pid'] for m,i,r in samples})
        design=hstack([csr_matrix(sc.transform(X)),tf.transform(doc)*3])
        if model=='3c':
            fit=LogisticRegression(C=.15,max_iter=1000).fit(design,y)
            continue
        pred=fit.predict_proba(design)[:,1]
        short=-np.array([x[0] for x in X])
        keys=[r['pid'] for m,i,r in samples]
        pids=sorted(set(keys))
        def agg(v):return np.array([np.sum(v[np.array(keys)==pid]) for pid in pids])
        for (m,i,r),p,v in zip(samples,pred,y):
            detail.append(dict(model=m,pid=r['pid'],i=i,win=v,prob=p))
        for share in [.25,.5,.75]:
            masks={}
            ties=np.array([sha(str(i)+'/'+k) for i,k in enumerate(keys)])
            for name,s in [('learned',pred),('short',short)]:
                masks[name]=np.zeros(len(y))
                masks[name][np.lexsort((ties,-s))[:round(len(y)*share)]]=1
            masks['random']=np.full(len(y),masks['learned'].mean())
            # Cluster inference on per-theorem count differences. Normalize by two
            # streams per active theorem. Report eligible-draw totals separately.
            for ref in ('short','random'):
                s1=masks['learned']*y;s2=masks[ref]*y
                out.append(dict(model=model,ref=ref,share=share,calls=masks['learned'].sum(),total_calls=len(y),
                  available=y.sum(),selected=s1.sum(),control=s2.sum(),auc=roc_auc_score(y,pred),
                  **comp(agg(s1)/2,agg(s2)/2)))
    export('gate',tests(out));export('gate_problem',detail)
if __name__=='__main__':run()
