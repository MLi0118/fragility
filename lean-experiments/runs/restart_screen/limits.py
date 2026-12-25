from route import *
from collections import defaultdict

def upper(e,total,deadline=np.inf):
    # Optimistic hindsight: whichever verified endpoint fits, including a restart
    # after any available first-stream endpoint (even a partial prefix).
    for c,a in e.a.items():
        if c>total:continue
        time=e.prefill+a.gen+a.verify
        if a.ok and time<=deadline:return 1
        if any(b.ok and j<=total-a.n and time+b.gen+b.verify<=deadline for j,b in e.b.items()):return 1
    return 0

def timed():
    es=list(archive('3c'))
    pred={}
    for g in range(5):
        pred.update(estimates([e for e in es if fold(e.pid)!=g],[e for e in es if fold(e.pid)==g]))
    vec=defaultdict(list)
    for e in es:
        for t in [512,768,1024]:
            r,vs=decisions(e,t,1536-t,pred)
            for k,v in vs.items():
                if k!='oracle':vec[k+'_'+str(t)].append(v)
        for k in ['recycle','quality','rate','early']:vec['staged_'+k].append(anytime(e,1536,k,pred))
    out=[]
    for time in [30,60,90,np.inf]:
        wins={k:np.array([x[0]*(x[2]<=time) for x in xs]) for k,xs in vec.items()}
        simple=[k for k in vec if k.startswith(('keep_','restart_','long_','retry_')) or k=='staged_recycle']
        best=max(simple,key=lambda k:wins[k].sum())
        wins['upper']=np.array([upper(e,1536,time) for e in es])
        for k,v in wins.items():
            assert (v<=wins['upper']).all()
            out.append(dict(seconds=time,policy=k,wins=v.sum(),best=best,ref=wins[best].sum(),**compare((v-wins[best]).reshape(-1,2).mean(1))))
    export('deadlines',out)
def schedule(e,source,total):
    # Run first stream until EOS or cap. Verify once. If unsolved and terminated,
    # start a fresh stream with the largest archived cap that fits.
    a=e.a[total]
    b=[c for c in source if c<=total-a.n]
    x=np.array([a.ok,a.n,1.])
    if not a.ok and a.eos and b:
        v=source[max(b)]
        x+=[v.ok,v.n,1]
    return x
def portfolio():
    ds={k:list(archive(k)) for k in ['goedel','deepseek','concise']}
    out=[];raw=[]
    for model in ds:
        es=ds[model]
        for total in (512,768,1024,1280,1536):
            vec=defaultdict(list)
            for i,e in enumerate(es):
                vec['any_endpoint_upper'].append([upper(e,total),0,0])
                vec['recycle'].append(schedule(e,e.b,total))
                for t in e.caps:
                    if t>=total:break
                    for key,v in zip(['keep','restart','long'],options(e,t,total-t)):
                        vec[key+str(t)].append(v[[0,1,3]])
                if model=='concise':continue
                other=ds['deepseek' if model=='goedel' else 'goedel'][i]
                assert other.pid==e.pid
                vec['switch'].append(np.mean([schedule(e,s,total) for s in (other.a,other.b)],axis=0))
            vec={k:np.array(v) for k,v in vec.items()}
            best=max([k for k in vec if k not in ['any_endpoint_upper','switch']],key=lambda k:(vec[k][:,0].sum(),-vec[k][:,1].sum()))
            for k in ['recycle','any_endpoint_upper']+(['switch'] if 'switch' in vec else []):
                x=vec[k];y=vec[best]
                assert k=='switch' or (x[:,0]<=vec['any_endpoint_upper'][:,0]).all()
                assert (y[:,0]<=vec['any_endpoint_upper'][:,0]).all()
                for split in ['combined','workbook','valid']:
                    mask=np.array([split in ['combined',e.split] for e in es])
                    a=x[mask];b=y[mask]
                    out.append(dict(model=model,total=total,split=split,policy=k,solves=a[:,0].sum(),ref=best,base=b[:,0].sum(),
                                tokens_per_solve=a[:,1].sum()/a[:,0].sum() if k!='any_endpoint_upper' else None,
                                baseline_tokens=b[:,1].sum()/b[:,0].sum(),**compare((a[:,0]-b[:,0]).reshape(-1,2).mean(1))))
                if total==1536:
                    for e,v,w in zip(es,x,y):raw.append(dict(model=model,pid=e.pid,arm=e.arm,policy=k,win=v[0],reference=w[0]))
    export('ceiling',out);export('ceiling_problem',raw)
if __name__=='__main__':
    timed();portfolio()
