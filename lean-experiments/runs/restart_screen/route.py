from study import *
from tokenizers import Tokenizer
from phase3c_policy import features,fold
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression,Ridge
from types import SimpleNamespace as NS

def archive(model):
    train=model=='3c'
    base=R/('phase3c' if train else 'phase4')
    rows=read(base/'protocol.json')['rows']
    root=base if train else base/model
    caps=[512,768,1024,1536] if train else list(range(256,1537,256))
    tok=Tokenizer.from_file(str((Path('../../runtime/deepseek-prover') if model=='deepseek'
              else Path(read(R/'cpu/manifest.json')['model']))/'tokenizer.json'))
    for row in rows:
        pid=row['problem_id']
        if train:pair=read(root/'raw'/(pid+'.json'))
        streams=[]
        for arm in ([0,1] if train else ['a','b']):
            raw=pair['draws'][arm] if train else read(root/'raw'/pid/(arm+'.json'))
            prompt=(pair if train else raw)['prompt_tokens']
            stream={}
            for c in caps:
                ids=raw['tokens'][:c]
                n=len(ids)
                v=read(root/'verified'/pid/f'{arm}_{n}.json')
                ok=int(v['status']=='solved')
                live=not (ok or v['stopped'])
                sec=raw['times'][str(n)] if train else 0
                assert not live or n==c
                x=None
                if live and c<1536:
                    text='  -- Plan:'+tok.decode(ids,skip_special_tokens=False)
                    x=features(text,[0.],prompt,v)[:12]
                stream[c]=NS(ok=ok,n=n,gen=sec,verify=v['seconds'],live=live,x=x,eos=v['stopped'],status=v['status'])
            streams.append(stream)
        for arm,(a,b) in enumerate([streams,streams[::-1]]):
            yield NS(pid=pid,split=row['split'],arm=arm,a=a,b=b,caps=caps,model=model,prefill=pair['prefill'] if train else 0)

def options(e,t,b):
    a=e.a[t]; k=e.a[t+b]; r=e.b[b]
    # Vector columns: outcome, generated tokens, segment time, checks
    start=np.array([a.ok,a.n,e.prefill+a.gen+a.verify,1])
    keep=np.array([k.ok,k.n,e.prefill+k.gen+a.verify+k.verify,2])
    new=start+np.array([r.ok,r.n,r.gen+r.verify,1])
    if a.ok:keep=new=start
    elif not a.live:keep=new
    long=np.array([k.ok,k.n,e.prefill+k.gen+k.verify,1])
    return keep,new,long

def predictors(e,t,b):
    return [*e.a[t].x,np.log(t/768),np.log(b/768),np.log((t+b)/1536)]
def train(es):
    X=[];Y=[]
    for e in es:
        for t in e.caps[:-1]:
            for b in e.caps:
                if not e.a[t].live or t+b not in e.caps:continue
                X.append(predictors(e,t,b))
                k,r,_=options(e,t,b)
                Y.append([k[0],r[0],(k[1]-t)/b,(r[1]-t)/b])
    scale=StandardScaler().fit(X); x=scale.transform(X)
    mods=[(LogisticRegression(C=.04) if j<2 else Ridge(alpha=25)).fit(x,y) for j,y in enumerate(np.array(Y).T)]
    def predict(test):
        z=scale.transform(test)
        return np.column_stack([m.predict_proba(z)[:,1] if j<2 else np.clip(m.predict(z),.1,1) for j,m in enumerate(mods)])
    return predict

def estimates(trainset,target):
    ids={e.pid for e in trainset}
    assert ids.isdisjoint({e.pid for e in target})
    keys=[];X=[]
    for e in target:
        for t in e.caps[:-1]:
            for b in e.caps:
                if t+b in e.caps and e.a[t].live:
                    keys.append((e.pid,e.arm,t,b));X.append(predictors(e,t,b))
    return dict(zip(keys,train(trainset)(X),strict=True))

def decisions(e,t,b,pred):
    a=e.a[t];k,r,l=options(e,t,b)
    results=dict(keep=k,restart=r,long=l,retry=l if not a.eos else r)
    pk=pr=ck=cr=None
    if a.live:pk,pr,ck,cr=pred[e.pid,e.arm,t,b]
    choose=dict(quality=a.live and pk>pr,rate=a.live and -np.log1p(-pk)/ck > -np.log1p(-pr)/cr,
                early=a.live and not a.x[0],oracle=(k[0],-k[1])>(r[0],-r[1]))
    for name,v in choose.items():results[name]=k if v else r
    assert all(v[1]<=t+b and v[0] in [0,1] for v in results.values())
    rec=dict(model=e.model,pid=e.pid,split=e.split,arm=e.arm,t=t,b=b,live=int(a.live),pk=pk,pr=pr,ck=ck,cr=cr,
             **{'choose_'+key:int(val) for key,val in choose.items()})
    return rec,results
def anytime(e,total,policy,pred):
    # Use only endpoints available from the archive. Stop on the first EOS, or cut
    # on a prefix decision, and spend at most the remaining budget on stream B.
    checks=0;time=e.prefill
    for c in e.caps:
        if c>total:break
        a=e.a[c]
        if c<total and not a.eos and policy=='recycle':continue
        checks+=1;time+=a.verify
        if a.ok or c==total and not a.eos:return np.array([a.ok,a.n,a.gen+time,checks])
        available=[k for k in e.caps if k<=total-a.n]
        if not available:
            if a.eos:return np.array([0,a.n,a.gen+time,checks])
            continue
        b=max(available)
        if a.live:
            if (e.pid,e.arm,c,b) not in pred:continue
            pk,pr,ck,cr=pred[e.pid,e.arm,c,b]
            if policy=='early' and not a.x[0]:continue
            if policy=='quality' and pk>=pr:continue
            if policy=='rate' and -np.log1p(-pk)/ck>=-np.log1p(-pr)/cr:continue
        r=e.b[b]
        return np.array([r.ok,a.n+r.n,a.gen+time+r.gen+r.verify,checks+1])
    raise AssertionError
def paired(a,b,timed):
    d=compare((a[:,0]-b[:,0]).reshape(-1,2).mean(1))
    for col,tag in [(1,'tokens'),(2,'seconds')]:
        if col==2 and not timed:continue
        def total(z):
            return z[:,[0,col]].reshape(-1,2,2).sum(1)
        aa=total(a);bb=total(b)
        w=weights(len(aa))
        def cost(v):return v[:,1]/v[:,0]
        gain=100*(1-cost(w@aa)/cost(w@bb))
        lo,hi=np.percentile(gain,[2.5,97.5])
        d.update({tag+'_per_solve':a[:,col].sum()/a[:,0].sum(),tag+'_saving_pct':100*(1-a[:,col].sum()*b[:,0].sum()/(b[:,col].sum()*a[:,0].sum())),tag+'_lo':lo,tag+'_hi':hi})
    return d
def run():
    source=list(archive('3c'))
    all_dec=[];out=[];bench=[];stage=[];detail=[];valid=[]
    for model in ['3c','goedel','deepseek','concise']:
        es=source if model=='3c' else list(archive(model))
        timed=model=='3c'
        if timed:
            pred={}
            for g in range(5):pred.update(estimates([e for e in es if fold(e.pid)!=g],[e for e in es if fold(e.pid)==g]))
        else:pred=estimates(source,es)
        if model in ['goedel','deepseek']:
            old={(r['pid'],int(r['arm']=='b'),int(r['t']),int(r['budget'])):r for r in csv.DictReader(open(R/'phase4'/model/'episodes.csv'))}
        if timed:
            old3={(r['problem_id'],int(r['arm']),int(r['checkpoint']),r['policy']):r for r in csv.DictReader(open(R/'phase3c/episodes.csv'))}
        caps=es[0].caps
        for total in caps:
            cuts=[t for t in caps if total-t in caps]
            if not cuts:continue
            combined={}
            for t in cuts:
                b=total-t
                records=[decisions(e,t,b,pred) for e in es]
                mat={k:np.array([x[1][k] for x in records]) for k in records[0][1]}
                for e,(r,vals) in zip(es,records):
                    for k,v in vals.items():
                        r[k]=int(v[0]);r[k+'_tokens']=int(v[1])
                        key={'keep':'resume','restart':'two','long':'long','early':'error'}.get(k)
                        if key and model in ['goedel','deepseek'] and (e.pid,e.arm,t,b) in old:
                            line=old[e.pid,e.arm,t,b]
                            assert (int(line[key]),int(line[key+'_tokens']))==tuple(v[:2])
                        if timed and total==1536 and key:
                            line=old3[e.pid,e.arm,t,key]
                            assert np.allclose(v[:3],[float(line[x]) for x in ['solved','tokens','total']])
                    all_dec.append(r)
                fixed=max(['keep','restart'],key=lambda k:(mat[k][:,0].sum(),-mat[k][:,1].sum()))
                for k,v in mat.items():
                    combined[k+'_'+str(t)]=v
                    ref='restart' if k=='keep' else fixed
                    out.append(dict(model=model,t=t,b=b,policy=k,solves=v[:,0].sum(),reference=ref,ref_solves=mat[ref][:,0].sum(),**paired(v,mat[ref],timed)))
                live=[r for r,_ in records if r['live']]
                if live:
                    avg=lambda key:np.mean([r[key] for r in live])
                    valid.append(dict(model=model,t=t,b=b,live=len(live),predicted=avg('pk')-avg('pr'),actual=avg('keep')-avg('restart'),
                        quality_keep=avg('choose_quality'),rate_keep=avg('choose_rate'),**{k:avg(k) for k in mat}))
            for k in ['recycle','early','quality','rate']:
                v=np.array([anytime(e,total,k,pred) for e in es])
                assert v[:,1].max()<=total
                combined['staged_'+k]=v
            simple=[k for k in combined if k.startswith(('keep_','restart_','long_','retry_')) or k=='staged_recycle']
            best=max(simple,key=lambda k:(combined[k][:,0].sum(),-combined[k][:,1].sum()))
            for k,v in combined.items():
                if k.startswith('oracle_'):continue
                bench.append(dict(model=model,total=total,policy=k,solves=v[:,0].sum(),reference=best,ref_solves=combined[best][:,0].sum(),mean_checks=v[:,3].mean(),**paired(v,combined[best],timed)))
                if total==1536 and (k.startswith('staged') or k==best or k in ('quality_256','rate_256','early_256','keep_256','restart_256')):
                    for e,x in zip(es,v):
                        detail.append(dict(model=model,pid=e.pid,arm=e.arm,split=e.split,policy=k,solved=x[0],tokens=x[1],checks=x[3],seconds=x[2] if timed else None))
            print(model,total,best,int(combined[best][:,0].sum()),{k:int(v[:,0].sum()) for k,v in combined.items() if k.startswith('staged') or k.endswith('_256')})
    for k,v in [('decision',all_dec),('routing',out),('bench',bench),('forecast',valid),('policy_problem',detail)]:export(k,v)
if __name__=='__main__':run()
