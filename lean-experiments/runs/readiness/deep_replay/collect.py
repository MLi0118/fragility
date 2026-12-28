"""GPU collection only. No generated text is executed in this process."""
import sys,json,time,secrets,fcntl,random
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from review_study import review
from live import Decoder,generate,save_atomic,seed,stream,ENDS
from setup_dev import read
from pins import sha

def originals(m):
    root=D.parent/'confirmation'/m
    status=read(root/'result.json')
    cases=sum([read(p)['cases'] for p in sorted(root.glob('group*.json'))],[])
    hits={c['index']:c for c in cases[:status['hits']+status['clean']] if c['hit'] and all(v['status']!='unknown' for v in c['outcomes'].values())}
    assert len(hits)==(16 if m=='goedel' else 15)
    return hits,cases

def schedule(m,hits,master):
    ids=list(hits)
    order=random.Random(seed(master,m,'tail')).sample(ids,3)
    blocks=[]
    for start,stop,which,step in [(0,16,ids,4),(16,32,order,8),(32,128,order[:1],24)]:
        for j in range(start,stop,step):
            tasks=[(i,t) for t in range(j,j+step) for i in which]
            random.Random(seed(master,m,'batch',j)).shuffle(tasks)
            blocks.append(tasks)
    return dict(model=m,master=master,ids=ids,tail=order,blocks=blocks,
                original=sha(D.parent/'confirmation'/m/'schedule.json'),lock=sha(D.parent/'lock.json'),
                plan=sha(D/'PLAN.md'),source=sha(D/'collect.py'))
def build(hits,m,master,i,t):
    h=hits[i]
    return dict(index=i,t=t,key=seed(master,m,'new',i,t),swap=False,prompt=h['prompt'],route='BST',
                ends={'A':h['ends']['A'][:128]},streams={})
def match(a,b,arms):
    for arm in arms:
        assert a['ends'][arm]==b['ends'][arm]
        for s,z in zip(a['streams'][arm],b['streams'][arm],strict=True):
            assert all(s[key]==z[key] for key in s if key!='slot')
def gather(dec,items,arms,label):
    dec.timings.clear()
    sets=[(c,arm) for arm in arms for c in items]
    generate(dec,sets,label)
    return dict(cases=items,timings=list(dec.timings))

def collect(m):
    folder=D/m
    folder.mkdir(exist_ok=True)
    summary=review(m)
    hits,prior=originals(m)
    target=folder/'plan.json'
    if not target.exists():
        save_atomic(target,schedule(m,hits,secrets.token_hex(32)))
    plan=read(target)
    master=plan['master']
    assert json.loads(json.dumps(schedule(m,hits,master)))==plan
    seeds={z['seed'] for c in prior for v in c['streams'].values() for z in v}
    for block in plan['blocks']:
        for i,t in block:
            c=build(hits,m,master,i,t)
            for arm in 'BST':
                for start in (ENDS if arm=='B' else [128]):
                    s=stream(c,arm,start)
                    assert s not in seeds
                    seeds.add(s)
    print(m,'historical review passed',summary,'tail indices',plan['tail'],flush=True)
    dec=Decoder(m)
    assert all(len(h['ends']['A'])>128 and not set(dec.cpu.eos).intersection(h['ends']['A'][:128]) for h in hits.values())
    before=time.monotonic()
    if not (folder/'old.json').exists():
        check=[dict(index=i,key=h['key'],swap=h['swap'],prompt=h['prompt'],ends={},streams={}) for i,h in reversed(list(hits.items()))]
        # First generate A in full, then repack the conditional S endings.
        a=gather(dec,check,'A','old-A')
        b=gather(dec,check,'S','old-S')
        a['timings'].extend(b['timings'])
        for c in check:match(c,hits[c['index']],'AS')
        save_atomic(folder/'old.json',a)
    for c in read(folder/'old.json')['cases']:match(c,hits[c['index']],'AS')
    print(m,'historical A and S exact path and score checks passed',flush=True)
    for j,block in enumerate(plan['blocks']):
        file=folder/f'block-{j:02}.json'
        if not file.exists():
            items=[build(hits,m,master,i,t) for i,t in block]
            z=gather(dec,items,'BST',f'new-{j}')
            z['plan']=sha(target)
            save_atomic(file,z)
        v=read(file)
        assert v['plan']==sha(target) and [[c['index'],c['t']] for c in v['cases']]==block
        print(m,'block',j,'triples',len(block),'elapsed',round(time.monotonic()-before),flush=True)
        if j==0 and not (folder/'repeat.json').exists():
            # One active slot in the same 12-slot geometry, with all neighbors masked.
            src=next(c for c in v['cases'] if all(z['slot']!=0 for a in 'BST' for z in c['streams'][a]))
            c=build(hits,m,master,src['index'],src['t'])
            extra=dict(cases=[c],timings=[])
            for arm in 'BST':extra['timings'].extend(gather(dec,[c],arm,'singleton')['timings'])
            match(c,src,'BST')
            save_atomic(folder/'repeat.json',extra)
            print(m,'singleton repeat passed',flush=True)
    save_atomic(folder/'generated.json',dict(plan=sha(target),elapsed=time.monotonic()-before))
if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    with (D/'gpu.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        m=sys.argv[1]
        assert m in ['goedel','deepseek']
        if m=='deepseek':assert (D/'goedel'/'verified.json').exists()
        collect(m)
