from check import *
from collections import Counter,defaultdict
import numpy as np
from scipy.stats import binomtest
from functools import lru_cache
def export(name,rows):
    rows=list(rows)
    with open(D/(name+'.csv'),'w') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader();w.writerows(rows)
@lru_cache(20)
def weights(n):return np.random.default_rng(31621).multinomial(n,[1/n]*n,10000)/n
def test(a,b):
    a,b=np.array(a,float),np.array(b,float)
    d=a-b;n=len(d);z=d[abs(d)>1e-10]
    wins=int((z>0).sum());loss=int((z<0).sum())
    ci=np.percentile(weights(n)@d*100,[2.5,97.5])
    if not len(z):p=1.
    elif np.ptp(abs(z))<1e-10:p=binomtest(wins,len(z)).pvalue
    elif len(z)<=16:
        signs=((np.arange(2**len(z))[:,None]>>np.arange(len(z)))&1)*2-1
        p=np.mean(np.abs(signs@z)>=abs(z.sum())-1e-10)
    else:
        rng=np.random.default_rng(203)
        p=(1+sum((np.abs((rng.integers(2,size=(1024,len(z)))*2-1)@z)>=abs(z.sum())-1e-10).sum() for _ in range(32)))/32769
    return dict(n=n,a=a.sum(),b=b.sum(),gain_pp=d.mean()*100,lo=ci[0],hi=ci[1],better=wins,worse=loss,p=p)
def holm(rows):
    m=0.
    for i,r in enumerate(sorted(rows,key=lambda a:a['p'])):
        m=max(m,min(1.,r['p']*(len(rows)-i)))
        r['p_holm']=m
    return rows
def record(r):
    s,b=r['s'],r['b']
    original=(r['raw'],r['seconds']) if 'raw' in r else (None if not b else cache(s,b))
    if isinstance(original,dict):original=int(original['ok']),original['seconds']
    if original is None:
        assert not b
        original=0,0
    ok,seconds=original
    root=cache(s,ROOTBODY)
    drop=proposal(b)
    real=bool(b and drop not in [ROOTBODY,'  '+CLOSE])
    if not ok:
        cf=cache(s,drop)
        assert cf
    done=ok or int(cf['ok']);alone=int(root['ok'])
    return dict(**{k:v for k,v in r.items() if k not in ['s','b','raw','seconds']},raw=ok,
            prefix=done,root_control=ok or alone,root=alone,
            advantage=done-(ok or alone),has_prefix=int(real),additional=int(done and not ok and not alone),
            possible=max(done,alone),prefix_calls=2-ok,root_first_calls=2-alone,
            root_first_tokens=r['n']*(1-alone),raw_s=seconds,
            prefix_s=seconds+(0 if ok else cf['seconds']),root_first_s=root['seconds']+(0 if alone else seconds),
            root_control_s=seconds+(0 if ok else root['seconds']),root_s=root['seconds'],
            fallback_key=sha(s+'\n'+drop) if not ok else '',root_key=sha(s+'\n'+ROOTBODY))
def index(rows):return {(r['model'],r['pid'],r['cap']):r for r in rows}
def score_fresh(z):
    assert len(z)==352
    export('fresh',z);idx=index(z)
    overview=[];contrasts=[]
    for model in arms:
        for t in (128,256):
            group=[r for r in z if r['model']==model and r['cap']==t]
            assert len(group)==(64 if model in ['aware','concise'] else 16)
            for split in ['both','valid','workbook']:
                sel=[r for r in group if split in ('both',r['split'])]
                totals={k:sum(r[k] for r in sel) for k in ['raw','prefix','root_control','root','possible','has_prefix','additional','n','prompt','prefix_calls','prefix_s','root_first_tokens','root_first_s','root_first_calls','root_control_s','raw_s','stopped']}
                overview.append(dict(model=model,cap=t,split=split,nproblems=len(sel),parsed=sum(bool(r['status']=='parsed') for r in sel),**totals))
                def compare(a,ref,k,cap=t):
                    zz=[idx[ref,r['pid'],cap] for r in sel]
                    contrasts.append(dict(model=model,cap=t,split=split,policy=a,ref=ref,refcap=cap,control=k,**test([r[a] for r in sel],[r[k] for r in zz])))
                for k in ['raw','root_control']:compare('prefix',model,k)
                if t==128:compare('prefix',model,'raw',256)
                if model!='concise':
                    for k in ['raw','prefix','advantage','root_control']:compare(k,'concise',k)
                    compare('prefix','concise','root_control')
                if model not in ('aware','concise'):compare('prefix','aware','prefix')
    export('fresh_summary',overview)
    primary=[r for r in contrasts if (r['model'],r['cap'],r['split'],r['policy'],r['ref'],r['control'])==('aware',256,'both','prefix','concise','prefix')]
    assert len(primary)==1
    holm([r for r in contrasts if r not in primary])
    export('fresh_tests',contrasts);print('Primary',primary[0])
    for t in [128,256]:
        for model in ['aware','concise']:
            q=[r for r in overview if r['model']==model and r['cap']==t and r['split']=='both'][0]
            print(t,model,q['raw'],q['prefix'],q['root_control'],q['additional'])
    # Compare all interventions on exactly the shared subgroup.
    sub=set(r['pid'] for r in z if r['model']=='lemma')
    export('shared16',[dict(model=m,t=t,**{k:sum(idx[m,p,t][k] for p in sub) for k in ['raw','prefix','root_control','additional','n','prefix_calls']}) for t in [128,256] for m in arms])
def score_archive(z):
    export('archive',z)
    out=[];cross=[]
    for m in ['goedel','deepseek','concise','3c']:
        ds=[r for r in z if r['model']==m]
        n=400 if m=='3c' else 240
        for t in sorted(set(r['cap'] for r in ds)):
            g=sorted((r for r in ds if r['cap']==t),key=lambda r:(r['pid'],r['idx']))
            assert len(g)==2*n and all(g[i]['pid']==g[i+1]['pid'] and [g[i]['idx'],g[i+1]['idx']]==[0,1] for i in range(0,2*n,2))
            def v(k):return np.array([r[k] for r in g],float).reshape(n,2)
            for level in ('single','two'):
                def u(k):return v(k).mean(1) if level=='single' else v(k).max(1)
                def cost(k,win):
                    a=v(k)
                    return a.mean() if level=='single' else (a+(1-v(win))*a[:,::-1]).mean()
                out.append(dict(model=m,cap=t,level=level,raw=u('raw').sum(),root=u('root').sum(),
                    ceiling=u('possible').sum(),prefix_output=cost('n','prefix'),root_first_output=cost('root_first_tokens','root_control'),
                    prefix_checks=cost('prefix_calls','prefix'),**test(u('prefix'),u('root_control'))))
            if t*2 in (512,1024,1536) and any(r['cap']==t*2 for r in ds):
                h=sorted((r for r in ds if r['cap']==2*t),key=lambda r:(r['pid'],r['idx']))
                cross.append(dict(model=m,t=t,**test(v('prefix').max(1),np.array([r['raw'] for r in h]).reshape(n,2).mean(1))))
    export('archive_summary',holm(out));export('frontier',holm(cross))
if __name__=='__main__':
    if 'archive' in sys.argv:score_archive([record(r) for r in archived()])
    if 'fresh' in sys.argv:score_fresh([record(r) for r in fresh()])
