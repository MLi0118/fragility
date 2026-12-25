"""Static strategy fixed across checkpoints. Never read the final outcome at proposal time."""
from search import *
def fallback(r,z):
    # Inputs are only the checkpoint text and compiler diagnostics.
    try:steps=inspect(r['body'])
    except ValueError:return '  '+z
    lines=r['body'].splitlines()
    bad=[e['pos']['line']-r['offset'] for e in r['errors'] if not e['data'].startswith('unsolved goals')]
    # Discard the trailing partial macro. Select a shorter cut if an earlier hard error exists.
    i=next((i for i,s in enumerate(steps) if any(s['start']<=l<=s['end'] for l in bad)),len(steps)-1)
    pre=''.join(s['text'] for s in steps[:i])
    if not pre.strip():return '  '+z
    pad=next((len(l)-len(l.lstrip()) for l in lines if l.strip() and not l.strip().startswith('--')),2)
    return pre+' '*pad+'all_goals ('+z+')'
def collect():
    # Arm A only, at the earliest available checkpoint for each model.
    for model in ['goedel','deepseek','3c']:
        is3=model=='3c'
        folder=R/('phase3c' if is3 else 'phase4')
        root=folder if is3 else folder/model
        t=512 if is3 else 256
        for r in read(folder/'protocol.json')['rows']:
            pid=r['problem_id']
            path=root/'verified'/pid/(('0_' if is3 else 'a_')+str(t)+'.json')
            if not path.exists():continue
            v=read(path)
            if v['stopped'] or v['status']=='solved':continue
            yield model,t,dict(pid=pid,split=r['split'],statement=r['statement'],body=v.get('body') or '',
                 offset=v['offset'],errors=[x for x in v.get('verification',{}).get('messages',[]) if x['severity']=='error'])
def batch(name,stream,workers):
    maps=[];jobs={}
    for model,t,r,arm,body in stream:
        k=sha(r['statement']+'\n'+body)
        maps.append(dict(model=model,t=t,pid=r['pid'],split=r['split'],arm=arm,key=k))
        jobs[k]=(r['statement'],body)
    write(D/(name+'_plan.json'),maps)
    start=time.monotonic()
    def one(k):
        f=D/'search'/(k+'.json')
        if not f.exists():
            s,b=jobs[k]
            write(f,dict(statement=s,body=b,**verify(pool,s,b)))
        return read(f)['ok']
    with Pool(workers) as pool,futures.ThreadPoolExecutor(workers) as ex:
        print(len(jobs),'jobs',flush=True)
        for i,t in enumerate(futures.as_completed([ex.submit(one,k) for k in sorted(jobs)]),1):
            win=t.result()
            if i%25==0 or win:print(i,win,round(time.monotonic()-start,2),flush=True)
def stream():
    for m,t,r in collect():
        yield m,t,r,'direct','  '+close()
        yield m,t,r,'compiler_exit',fallback(r,close())
if __name__=='__main__':batch('exit',stream(),3)
