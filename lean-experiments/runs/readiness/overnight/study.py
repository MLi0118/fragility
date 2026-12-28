"""DeepSeek sampler separated from the sandboxed verifier via atomic batch files."""
import sys,random,time,json,hashlib,secrets,fcntl,os
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from setup_dev import read
from live import make_trial,Decoder,Judge,generate,seed,save_atomic
from guard import guard
from pins import sha
M='deepseek'
pool=read(D.parent/'population.json')
def schedule(master,n,tag):
    return dict(master=master,n=n,model=M,tag=tag,source=sha(D/'study.py'),design=sha(D/(tag+'.md' if tag!='dev' else 'DESIGN.md')),
                lock=sha(D.parent/'lock.json'),indices=[random.Random(seed(master,'draw',i)).randrange(len(pool)) for i in range(n)])
def arm_case(h,key,route,t=-1):
    return dict(index=h['index'],t=t,key=key,swap=False,prompt=h['prompt'],row=h['row'],ends={'A':h['ends']['A'][:128]},streams={},route=route)
def build_screen(dec,p,i):
    c=make_trial(dec.cpu,p['master'],M,i,pool[p['indices'][i]])
    c['route']='ASTB'
    c['fair']=int(seed(c['key'],'fair')%2)
    return c
def screen(dec,p,idx):
    cases=[build_screen(dec,p,i) for i in idx]
    generate(dec,[(c,'A') for c in cases],'A')
    extra=[arm_case(c,seed(c['key'],'fourth'),'S') for c in cases]
    generate(dec,[(c,a) for a in 'ST' for c in cases]+[(u,'S') for u in extra],'siblings')
    if p['tag']=='dev':
        generate(dec,[(c,'B') for c in cases],'B')
    else:
        for c in cases:c['route']='AST'
    for c,u in zip(cases,extra):
        c.pop('cost');c.pop('outcomes')
        c['fourth']=u
    return cases
def gen_batch(dec,p,stage,tasks,hits):
    dec.timings.clear()
    if stage=='screen':cases=screen(dec,p,tasks)
    else:
        arms='B' if stage=='ref' else 'BST'
        cases=[arm_case(hits[i],seed(p['master'],'future',i,t),arms,t) for i,t in tasks]
        generate(dec,[(c,a) for a in arms for c in cases],stage)
    return dict(cases=cases,timings=list(dec.timings))
def label(j,c):
    out={}
    for a in c['route']+('U' if 'fourth' in c else ''):
        u,r=(c['fourth'],'S') if a=='U' else (c,a)
        if not u['streams'][r]:
            assert r in 'ST' and c['ends']['A']==u['ends'][r]
            out[a]=dict(status=out['A']['status'],absorbed=True)
        else:
            out[a]=j.check(c['row'],u['ends'][r])
    return out
def wait_file(f,folder,other):
    while not f.exists():
        if (folder/(other+'.error')).exists():raise RuntimeError('other process halted')
        time.sleep(2)
    return read(f)
def score(j,c):return c['outcomes'][j]['status']
def status(v):return None if v=='unknown' else int(v!='solved')
def screen_code(c):
    v=[status(score(j,c)) for j in 'ASTU']
    if None in v:return -1
    return sum(v)
def reference(c):
    return status(score('B',c))
def step(c):
    b,s,t=[status(score(j,c)) for j in 'BST']
    if b is None:return None
    if 0 in [s,t]:return b
    if s is None or t is None:return None
    return b-1
def active(cs):
    lead=1
    for c in sorted(cs,key=lambda r:r['t']):
        z=step(c)
        if z is None:return None
        lead+=z
        if not lead:return 0
    return lead
def gate(c):
    k=screen_code(c)
    if k<0:return None
    if k in (0,4) or (k==1 and not c['fair']):return 0
    return reference(c)
def waves(ids,start,end,p):
    tasks=[[i,t] for i in ids for t in range(start,end)]
    random.Random(seed(p['master'],'order',start)).shuffle(tasks)
    return tasks
def stage_plan(stage,tasks,sz):
    return [dict(stage=stage,tasks=tasks[j:j+sz]) for j in range(0,len(tasks),sz)]
def attach(c,v):
    c['outcomes']=v
    if 'fourth' in c:
        u=c['fourth']
        u['outcomes']={'S':v['U'],'A':v['A']}
    return c
def split_guard(cpu,cases):
    return guard(cpu,cases+[c['fourth'] for c in cases if 'fourth' in c])
def fetch(folder,j):
    raw=folder/f'raw-{j:04}.json'
    z=read(raw)
    v=read(folder/f'lean-{j:04}.json')
    assert v['raw']==sha(raw) and z['plan']==sha(folder/'schedule.json')
    return [attach(c,x) for c,x in zip(z['cases'],v['labels'],strict=True)]
def run_gpu(folder,tag,n):
    folder.mkdir(exist_ok=True)
    f=folder/'schedule.json'
    if not f.exists():
        assert not list(folder.glob('raw*'))
        save_atomic(f,schedule(secrets.token_hex(32),n,tag))
    p=read(f)
    assert p==schedule(p['master'],n,tag)
    before=time.monotonic()
    dec=Decoder(M)
    prev=[];index=0
    def run(stage,tasks,sz,hits):
        nonlocal index
        a=index
        for b in stage_plan(stage,tasks,sz):
            file=folder/f'raw-{index:04}.json'
            if not file.exists():
                z=gen_batch(dec,p,stage,b['tasks'],hits)
                save_atomic(file,dict(z,plan=sha(f),**b))
            data=read(file)
            assert data['tasks']==b['tasks'] and data['stage']==stage and data['plan']==sha(f)
            print('generated',index,stage,len(b['tasks']),round(time.monotonic()-before),flush=True)
            index+=1
        out=[]
        for j in range(a,index):
            while not (folder/f'lean-{j:04}.json').exists():
                if list(folder.glob('worker*.error')):raise RuntimeError('verifier halted')
                time.sleep(2)
            out.extend(fetch(folder,j))
        prev.extend(out)
        print('checked',stage,len(out),'streams',split_guard(dec.cpu,prev),'seconds',round(time.monotonic()-before),flush=True)
        return out
    base=run('screen',list(range(n)),12,{})
    if tag=='dev':
        hits={c['index']:c for c in base if screen_code(c) in (1,2,3) and reference(c)==1}
        assert len(hits)<=83
        y=run('first',waves(hits,0,16,p),24,hits)
        survivors=[i for i in hits if active([z for z in y if z['index']==i])]
        run('tail',waves(survivors,16,32,p),24,hits)
    else:
        from confirm import execute
        execute(p,base,run)
    save_atomic(folder/'done.json',dict(plan=sha(f),batches=index,elapsed=time.monotonic()-before))
def worker(folder,k,total):
    wait_file(folder/'schedule.json',folder,'gpu')
    with Judge(M) as judge:
        j=k
        while True:
            raw=folder/f'raw-{j:04}.json'
            while not raw.exists():
                if (folder/'done.json').exists():return
                if (folder/'gpu.error').exists():raise RuntimeError('generation failed')
                time.sleep(2)
            v=folder/f'lean-{j:04}.json'
            if not v.exists():
                t0=time.monotonic()
                data=read(raw)
                out=[label(judge,c) for c in data['cases']]
                cases=[attach(c,x) for c,x in zip(data['cases'],out)]
                split_guard(judge.cpu,cases)
                save_atomic(v,dict(labels=out,raw=sha(raw),seconds=time.monotonic()-t0))
            print('verified',j,flush=True)
            j+=total
if __name__=='__main__':
    assert __debug__
    tag,who=sys.argv[1:3]
    folder=D/tag
    folder.mkdir(exist_ok=True)
    with (folder/(who+'.lock')).open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:
            if who=='gpu':run_gpu(folder,tag,480 if tag=='dev' else int(sys.argv[3]))
            else:worker(folder,int(who[6:]),int(sys.argv[3]))
        except BaseException:
            (folder/(who+'.error')).touch()
            raise
