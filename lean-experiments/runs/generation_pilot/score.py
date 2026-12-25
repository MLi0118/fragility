from gen import *
from collections import defaultdict,Counter
import numpy as np,csv
from scipy.stats import binomtest
from functools import lru_cache
def export(file,rows):
    with open(D/(file+'.csv'),'w') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader();w.writerows(rows)
@lru_cache(32)
def weights(n):
    return np.random.default_rng(303).multinomial(n,[1/n]*n,size=10000)/n
def comp(a,b):
    a=np.asarray(a);b=np.asarray(b)
    d=a-b
    lo,hi=np.percentile(weights(len(d))@d,[2.5,97.5])*100
    w=(d>0).sum();l=(d<0).sum()
    if set(np.abs(d))<={0,1}:p=binomtest(w,w+l).pvalue if w+l else 1
    else:
        z=d[d!=0]
        if len(z)<=16:
            s=((np.arange(2**len(z))[:,None]>>np.arange(len(z)))&1)*2-1
            p=(abs(s@z)>=abs(z.sum())).mean()
        else:
            gen=np.random.default_rng(25)
            p=(1+sum((abs((gen.integers(2,size=(1024,len(z)))*2-1)@z)>=abs(z.sum())).sum() for _ in range(32)))/32769
    return dict(n=len(d),wins=a.sum(),ref_wins=b.sum(),delta_pp=d.mean()*100,lo=lo,hi=hi,p=p,better=w,worse=l)
def tests(rows):
    q=sorted(rows,key=lambda x:x['p']);mx=0
    for i,r in enumerate(q):
        mx=max(mx,min(1,(len(q)-i)*r['p']));r['holm']=mx
    return rows
@lru_cache(None)
def base(m,pid,i):
    is3=m=='3c'
    root=R/'phase3c' if is3 else R/'phase4'/m
    t=512 if is3 else 256
    a=str(i) if is3 else 'ab'[i]
    if is3:
        pair=read(root/'raw'/(pid+'.json'));d=pair['draws'][i]
    else:d=read(root/'raw'/pid/(a+'.json'))
    n=len(d['tokens'])
    res={}
    for key,end in [('cap',min(t,n)),('full',n),('mid',min(2*t,n))]:
        v=read(root/'verified'/pid/f'{a}_{end}.json')
        res[key]=int(v['status']=='solved');res[key+'_n']=end;res[key+'_check']=v['seconds']
        res[key+'_gen']=pair['prefill']+d['times'][str(end)] if is3 else 0
        if key=='cap':res['live']=int(not v['stopped'] and not res[key])
    return res
def load(names,only=None):
    q=defaultdict(dict)
    for name in names:
        for r in read(D/(name+'_plan.json')):
            if only and not only(r):continue
            f=D/'search'/(r['key']+'.json')
            d=read(f)
            assert sha(d['statement']+'\n'+d['body'])==r['key']
            arm=r['arm'];i=0
            if arm.startswith(('a_','b_')):i=int(arm.startswith('b_'));arm=arm[2:]
            if arm=='drop_last':arm='drop'
            vals=q[r['model'],r['pid'],i]
            vals.update(split=r['split'],model=r['model'],pid=r['pid'],i=i)
            vals[arm]=int(d['ok']);vals[arm+'_s']=d['seconds'];vals[arm+'_key']=r['key']
    return q
def completed(names):
    data=load(names,lambda r:not r.get('t'))
    table=[];detail=[]
    for m in ['3c','goedel','deepseek']:
        group=[r for r in data.values() if r['model']==m]
        arms=[k[:-4] for k in group[0] if k.endswith('_key')]
        for r in group:
            b=base(m,r['pid'],1)
            r.update(restart=b['full'],restart_n=b['full_n'],union=max(r[k] for k in arms))
        detail+=group
        for arm in arms+['union','restart']:
            for ref in ['restart','direct']:
                if arm==ref:continue
                table.append(dict(model=m,policy=arm,ref=ref,
                    **comp([r[arm] for r in group],[r[ref] for r in group]),
                    new_vs_both=sum(r[arm] and not r['direct'] and not r['restart'] for r in group),
                    mean_s=np.mean([r[arm+'_s'] for r in group]) if arm in arms else None))
    export('completed',tests(table));export('completed_problem',detail)
def early(names):
    data=load(names,lambda r:r.get('t',1))
    table=[];detail=[]
    rep='replica' in names
    for model in ['3c','goedel','deepseek']:
        rows=read(R/('phase3c' if model=='3c' else 'phase4')/'protocol.json')['rows']
        recs=[]
        for r in rows:
            pid=r['problem_id']
            for i in range(1+rep):
                q=base(model,pid,i)
                cand=data.get((model,pid,i),{})
                assert bool(q['live'])==bool(cand)
                rec=dict(pid=pid,model=model,split=r['split'],i=i,**q)
                methods=['direct','compiler_exit']
                if 'reclaim' in names:methods.append('drop')
                if rep:methods.append('intro')
                if 'claims' in names:methods.append('sketch')
                for method in methods:
                    if i and method in ('compiler_exit','sketch'):continue
                    win=cand.get(method,0)
                    if q['live']:assert method in cand
                    rec[method]=max(win,q['cap'])
                    rec[method+'_s']=cand.get(method+'_s',0)
                    rec[method+'_full']=max(rec[method],q['full'])
                    rec[method+'_n']=q['cap_n'] if rec[method] else q['full_n']
                    if model=='3c':
                        rec['baseline_seconds']=q['full_gen']+q['full_check']
                        rec[method+'_seconds']=(q['cap_gen'] if rec[method] else q['full_gen'])+q['cap_check']+rec[method+'_s']+(q['full_check'] if q['live'] and not win else 0)
                if rep:
                    rec['root_union']=max(rec['direct'],rec['intro'])
                    rec['root_plus_drop']=max(rec['root_union'],rec['drop'])
                recs.append(rec)
        detail+=recs
        for index in (['A','B','both'] if rep else ['A']):
            sel=[r for r in recs if index=='both' or r['i']==int(index=='B')]
            def values(key):return np.array([r[key] for r in sel],float).reshape(len(rows),-1).mean(1)
            for arm in methods:
                if arm not in sel[-1] or (index!='A' and arm in ['compiler_exit','sketch']):continue
                for ref in ['cap','direct','mid']+(['intro','root_union'] if rep and arm=='drop' else []):
                    if arm==ref:continue
                    table.append(dict(model=model,draw=index,arm=arm,reference=ref,**comp(values(arm),values(ref))))
                table.append(dict(model=model,draw=index,arm=arm+'+fallback',reference='full',
                   **comp(values(arm+'_full'),values('full')),
                   output_saved_pct=100*(1-values(arm+'_n').sum()/values('full_n').sum()),
                   verifier_extra=values('live').sum(),mean_extra_s=values(arm+'_s').mean(),
                   seconds_saved_pct=100*(1-values(arm+'_seconds').sum()/values('baseline_seconds').sum()) if model=='3c' else None))
            if rep:
                table.append(dict(model=model,draw=index,arm='root_plus_drop',reference='root_union',**comp(values('root_plus_drop'),values('root_union'))))
    export('early',tests(table));export('early_problem',detail)
def fresh():
    rows=[]
    for i,r in enumerate(read(D/'plan.json')):
        v=read(D/'fresh'/f'{i}.json');d=read(D/'raw'/f'{i}.json')
        rows.append(dict(pid=r['pid'],arm=r['arm'],prompt=len(r['ids']),n=len(d['tokens']),eos=d['stopped'],status=v['parsed'],ok=int(v['ok']),seconds=v['seconds']))
    export('fresh_problem',rows)
    table=[]
    for arm in ['restart','repair','change','lemma']:
        rr=[x for x in rows if x['arm']==arm]
        table.append(dict(arm=arm,**comp([x['ok'] for x in rr],[x['ok'] for x in rows if x['arm']=='restart']),
             parsed=sum(x['status']=='parsed' for x in rr),eos=sum(x['eos'] for x in rr),output=sum(x['n'] for x in rr),prompt=sum(x['prompt'] for x in rr)))
    export('fresh',tests(table))
if __name__=='__main__':
    completed(['search','reclaim','claims'])
    early(['exit','reclaim','claims','replica'])
    fresh()
