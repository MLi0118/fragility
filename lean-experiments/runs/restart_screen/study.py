import csv,json,hashlib,functools,itertools
from pathlib import Path
import numpy as np
R=Path('..')
def read(p):return json.loads(p.read_text())
def export(name,rows):
    with open(name+'.csv','w') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
        w.writeheader();w.writerows(rows)
def integrity():
    out=[]
    for stage in ['phase3b','phase3c','phase4']:
        folder=R/stage
        obj=read(folder/'artifacts.json')
        for path,h in obj.get('hashes',obj).items():
            if not path.endswith(('.json','.csv')): continue
            p=(folder if stage=='phase3b' else R/"..")/path
            assert hashlib.sha256(p.read_bytes()).hexdigest()==h,p
            out.append(dict(file=p,sha256=h))
    export('sources',out)
    print('Verified files',len(out))
@functools.lru_cache(8)
def weights(n):
    return np.random.default_rng(101).multinomial(n,np.full(n,1/n),size=10000)/n
def compare(x):
    x=np.array(x,float)*100
    n=len(x)
    lo,hi=np.percentile(weights(n)@x,[2.5,97.5])
    z=x[abs(x)>1e-9]
    if len(z)<=16:
        a=np.arange(2**len(z))[:,None]
        s=((a>>np.arange(len(z)))&1)*2-1
        p=np.mean(abs(s@z)>=abs(z.sum())-1e-8)
    else:
        gen=np.random.default_rng(321)
        hits=sum((abs((gen.integers(0,2,size=(1024,len(z)))*2-1)@z)>=abs(z.sum())-1e-8).sum() for _ in range(32))
        p=(hits+1)/32769
    return dict(n=n,delta_pp=x.mean(),lo=lo,hi=hi,p=p,better=(x>1e-8).sum(),worse=(x< -1e-8).sum())
def repeat(name,items):
    # Distinct indices for deciding and testing. Average all symmetric splits.
    out=[]
    for pid,k,r in items:
        assert len(k)==len(r)
        n=len(k)
        for t in range(1,n):
            ks,rs=np.array(k),np.array(r)
            scores=[]
            for ids in itertools.combinations(range(n),t):
                train=np.isin(np.arange(n),ids)
                diff=ks[train].mean()-rs[train].mean()
                w=.5+.5*np.sign(diff)
                scores.append([w*ks[~train].mean()+(1-w)*rs[~train].mean(),
                            max(ks[train].mean(),rs[train].mean()),int(diff>0),int(diff<0)])
            picked,apparent,pk,pr=np.mean(scores,axis=0)
            out.append(dict(corpus=name,pid=pid,pilots_per_action=t,keep=ks.mean(),restart=rs.mean(),
                    picked=picked,apparent=apparent,pick_keep=pk,pick_restart=pr))
    return out
def run():
    integrity()
    rep=[];pair=[]
    for model in ['goedel','deepseek']:
        root=R/'phase4'/model
        items=[]
        for row in read(root/'repeats.json'):
            pid=row['pid']
            def result(arm,cap):
                d=read(root/'raw'/pid/(arm+'.json'))
                n=min(len(d['tokens']),cap)
                v=read(root/'verified'/pid/f'{arm}_{n}.json')
                assert (v['pid'],v['end'],v['arm'])==(pid,n,arm)
                return np.array([int(v['status']=='solved'),n,n+d['prompt_tokens'],1,v['seconds']])
            assert result('a',768)[0]==0
            k=[result('keep'+i,768) for i in '12']
            r=[result('new'+i,768) for i in '12']
            full=result('b',1536)
            first=result('a',1536)[0]
            assert row['keep']==[first]+[x[0] for x in k]
            assert row['new']==[result('b',768)[0]]+[x[0] for x in r]
            items.append((pid,row['keep'],row['new']))
            def seq(x,y):return x+(1-x[0])*y
            def both(a,b):return (seq(a,b)+seq(b,a))/2
            policies={'full':full,'one_keep':np.mean(k,0),'two_keep':both(*k),'one_short':np.mean(r,0),
                      'two_short':both(*r),'mix':np.mean([both(a,b) for a in k for b in r],0)}
            for pol,v in policies.items():
                pair.append(dict(model=model,pid=pid,split=row['split'],failed_full=int(not first),policy=pol,
                                 win=v[0],tokens=v[1],cold_units=v[2],checks=v[3],verification_s=v[4]))
        rep+=repeat(model,items)
    for name in ['continue','repair']:
        items=[]
        for d in read(R/'phase3b/trials.json'):
            a=d['actions']
            if not a or d['preferred']=='restart':continue
            pref=d['preferred']
            if (pref=='continue')!=(name=='continue'):continue
            def y(k):return [int(z['status']=='solved') for z in a[k]]
            items.append((d['problem_id'],y(pref),y('restart')))
        rep+=repeat('3B.'+name,items)
    export('pilot_problem',rep); export('budget_problem',pair)
    out=[]
    for model,t in sorted({(r['corpus'],r['pilots_per_action']) for r in rep}):
        rows=[r for r in rep if r['corpus']==model and r['pilots_per_action']==t]
        vec=lambda k:np.array([x[k] for x in rows])
        fixed=max(['keep','restart'],key=lambda k:vec(k).mean())
        out.append(dict(corpus=model,pilots=t,best=fixed,**{k:vec(k).mean() for k in ['keep','restart','picked','apparent']},
                        **compare(vec('picked')-vec(fixed))))
    export('pilot',out)
    out=[]
    for model in ['goedel','deepseek']:
        for sample in ('live','failed_full','valid','workbook'):
            rows=[r for r in pair if r['model']==model and (sample=='live' or r['split']==sample or (sample=='failed_full' and r['failed_full']))]
            if not rows:continue
            def v(k,field='win'):return np.array([r[field] for r in rows if r['policy']==k])
            for k,ref in [('one_keep','full'),('two_keep','full'),('two_keep','two_short'),('one_keep','one_short'),('mix','full'),('mix','two_keep'),('two_short','full')]:
                out.append(dict(model=model,sample=sample,rule=k,reference=ref,solves=v(k).sum(),ref_solves=v(ref).sum(),
                            **compare(v(k)-v(ref)),**{prefix+f:v(pol,f).mean() for f in ['tokens','cold_units','checks','verification_s']
                            for prefix,pol in [('',k),('ref_',ref)]}))
    export('budget',out)
if __name__=='__main__':run()
