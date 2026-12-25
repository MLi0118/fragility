from gate import *
from sklearn.metrics import roc_auc_score
def run_ablation():
    test=[];sign=[]
    d=load(['reclaim','replica'],lambda x:x.get('t'))
    for model in ['3c','goedel','deepseek']:
        samples=[(m,i,r) for i in [0,1] for m,t,r in collect_arm(i) if m==model]
        X,doc=zip(*(fields(dict(r,body='')) for m,i,r in samples))
        y=np.array([d[m,r['pid'],i]['drop'] for m,i,r in samples])
        if model=='3c':
            sc=StandardScaler().fit(X)
            tf=TfidfVectorizer(analyzer='char',ngram_range=(2,4),min_df=3,sublinear_tf=True).fit(doc)
        x=hstack([csr_matrix(sc.transform(X)),tf.transform(doc)*3])
        if model=='3c':
            clf=LogisticRegression(C=.15,max_iter=1000).fit(x,y)
            continue
        pred=np.array([float(x['prob']) for x in csv.DictReader(open(D/'gate_problem.csv')) if x['model']==model])
        stmt=clf.predict_proba(x)[:,1]
        small=-np.array([x[0] for x in X])
        keys=[r['pid'] for m,i,r in samples]
        ties=[sha(str(i)+'/'+r['pid']) for m,i,r in samples]
        pids=sorted(set(keys))
        seconds=np.array([d[m,r['pid'],i]['drop_s'] for m,i,r in samples])
        final=np.array([base(m,r['pid'],i)['full'] for m,i,r in samples])
        beyond=np.array([base(m,r['pid'],i)['full_n']-256 for m,i,r in samples])
        bins=[r['split'] for m,i,r in samples]
        def group(v):return np.array([np.sum(v[np.array(keys)==pid])/2 for pid in pids])
        for share in [.25,.5,.75]:
            for label,score in [('with_prefix',pred),('statement_only',stmt),('short',small)]:
                mask=np.zeros(len(y));mask[np.lexsort((ties,-score))[:round(share*len(y))]]=1
                z=mask*y
                if label=='with_prefix':ref=z
                if label=='statement_only':
                    sign.append(dict(model=model,share=share,**comp(group(ref),group(z))))
                for subset in ['both','workbook','valid']:
                    sel=np.array([v==subset or subset=='both' for v in bins])
                    test.append(dict(model=model,share=share,policy=label,split=subset,n=sel.sum(),calls=mask[sel].sum(),
                        available=y[sel].sum(),solved=z[sel].sum(),unique_vs_full=(z*(1-final))[sel].sum(),
                        saved_output_tokens=(z*beyond)[sel].sum(),verifier_seconds=(mask*seconds)[sel].sum(),
                        auc=roc_auc_score(y[sel],score[sel]) if len(set(y[sel]))>1 else None))
    export('ablation',test);export('ablation_tests',tests(sign))
if __name__=='__main__':run_ablation()
