"""Isolate all calls in new Lean REPL processes. Do not write to acquisition ledgers."""
from independent import *
import sys,os,time
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(O))
from check_timeout import LongJudge
import judge
from collections import defaultdict
assert judge.OPTIONS=="set_option maxHeartbeats 50000\nset_option maxRecDepth 1000\n"
tags=['external','goedel','prior']
def inventory(tag):
    root=(D/tag if tag!='prior' else O/'test')
    items={}
    for f in sorted(root.glob('raw-*.json')):
        b=read(f)
        if tag=='prior' and b['stage'] not in ('screen','ref','first'):continue
        labels=read(f.with_name(f.name.replace('raw','lean')))
        assert labels['raw']==sha(f)
        for c,y in zip(b['cases'],labels['labels'],strict=True):
            for a,d in y.items():
                if d.get('absorbed'):continue
                tokens=c['ends'][a] if a!='U' else c['fourth']['ends']['S']
                ident=hashlib.sha256(json.dumps([c['row']['statement'],tokens]).encode()).hexdigest()
                obj=items.setdefault(ident,dict(row=c['row'],tokens=tokens,uses=[]))
                obj['uses'].append((b['stage'],c['index'],c.get('t',-1),a,d['status']))
    return items
def init(model):
    global runner
    runner=LongJudge(model)
def twice(name,row,tokens):
    with runner as j:
        assert all(g.process is None for p in [j.first,j.second] for g in p.workers)
        r=j.check(row,tokens,duplicate=True)
    if r['status']=='solved':assert r['first']['verification']['audit']==r['second']['verification']['audit']
    return dict(key=name,out=r)
def execute(tag):
    start=time.monotonic()
    path=D/'fresh'/(tag+'.jsonl')
    done={json.loads(l)['key'] for l in path.open()} if path.exists() else set()
    data=inventory(tag)
    print(tag,'unique',len(data),'already complete',len(done),flush=True)
    jobs=[(k,v['row'],v['tokens']) for k,v in data.items() if k not in done]
    random.Random(856122).shuffle(jobs)
    # Difficult candidates run early. Never choose by solved/failure in the new verifier.
    jobs.sort(key=lambda r: not any(y[-1] in ('resource_failure','unknown') for y in data[r[0]]['uses']))
    model='goedel' if tag=='goedel' else 'deepseek'
    with path.open('a') as out,ProcessPoolExecutor(mp_context=__import__("multiprocessing").get_context("spawn"),max_workers=10,initializer=init,initargs=(model,)) as pool:
        futures=[pool.submit(twice,*row) for row in jobs]
        for f in as_completed(futures):
            r=f.result();assert r['key'] not in done
            done.add(r['key'])
            print(json.dumps(r,ensure_ascii=False),file=out,flush=True)
            if len(done)%100==0:print(tag,len(done),len(data),round(time.monotonic()-start),flush=True)
    assert set(data)==done
    print(tag,'complete',len(done),round(time.monotonic()-start),flush=True)
if __name__=='__main__':
    assert os.environ['LEAN_NUM_THREADS']=='1' and __debug__
    for tag in tags:execute(tag)
