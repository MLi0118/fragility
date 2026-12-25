"""Action-level exponential tilt sensitivity and independent consistency checks."""
from study import *
from scipy.special import expit
def rows(k):
    with open(k+'.csv') as f:return list(csv.DictReader(f))
def run():
    allrows=rows('decision')
    out=[]
    for m in ['3c','goedel','deepseek','concise']:
        for t in ([512,768,1024] if m=='3c' else range(256,1536,256)):
            z=[r for r in allrows if r['model']==m and int(r['t'])==t and int(r['b'])+t==1536]
            def vec(k):return np.array([float(r[k] or .5) if r[k]=='' else float(r[k]) for r in z])
            k,r=vec('keep'),vec('restart')
            # For non-live slots k and r coincide, so weights are immaterial.
            assert np.all(k[vec('live')==0]==r[vec('live')==0])
            for method in ('quality','rate'):
                def score(p,c):return p if method=='quality' else -np.log1p(-p)/c
                d=score(vec('pk'),vec('ck'))-score(vec('pr'),vec('cr'))
                assert np.all(np.where(d>0,k,r)==vec(method))
                for strength in [0,1,4,16,64,float('inf')]:
                    w=expit(strength*d) if np.isfinite(strength) else (d>0).astype(float)
                    v=w*k+(1-w)*r
                    ref=k if k.sum()>r.sum() else r
                    tok=w*vec('keep_tokens')+(1-w)*vec('restart_tokens')
                    out.append(dict(model=m,t=t,method=method,strength=strength,expected=v.sum(),best_same_cut=ref.sum(),
                             tokens_per_solve=tok.sum()/v.sum(),**compare((v-ref).reshape(-1,2).mean(1))))
    export('tilt',out)
    for m in ['3c','goedel','deepseek','concise']:
        z=[r for r in out if r['model']==m]
        win=max(z,key=lambda r:r['expected'])
        print(m,'best tilt on 1536',win['expected'],win['t'],win['strength'],win['method'])
    assert compare([0]*3)['p']==1 and compare([1]*4)['p']==.125
    def single(table,**kw):
        v=[r for r in rows(table) if all(r[k]==str(value) for k,value in kw.items())]
        assert len(v)==1
        return v[0]
    for m,n in [('goedel',51),('deepseek',9)]:
        z=[r for r in rows('budget_problem') if r['model']==m]
        assert len(z)==6*n
        for a in z:
            assert float(a['tokens'])<=1536 and int(a['failed_full']) in (0,1)
        assert sum(float(a['win']) for a in z if a['policy']=='two_keep')==(12 if m=='goedel' else 2)
    for m in ['3c','goedel','deepseek','concise']:
        if m=='3c':u=single('deadlines',seconds='inf',policy='upper')['wins']
        else:u=single('ceiling',model=m,total=1536,split='combined',policy='any_endpoint_upper')['solves']
        assert all(float(r['solves'])<=float(u) for r in rows('bench') if r['model']==m and r['total']=='1536')
    a=single('pilot',corpus='3B.continue',pilots=2)
    assert int(a['n'])==26 and np.isclose(float(a['keep']),28/104)
    print('Checks passed')
if __name__=='__main__':run()
