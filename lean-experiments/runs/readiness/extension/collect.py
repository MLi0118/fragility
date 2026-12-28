"""Two prospective replications, local GPU generation and sandboxed Lean workers."""
from pathlib import Path
import sys,time,fcntl,json,random,secrets,hashlib
D=Path(__file__).resolve().parent
O=D.parent/'overnight'
sys.path.extend([str(O),str(D.parent)])
from scores import F,S,critical
import study,pins
from study import read,sha,save_atomic,seed,generate,arm_case,fetch,stage_plan,screen_code,reference,status,score,waves
from extended_guard import guard
from check_timeout import LongJudge
study.Judge=LongJudge
study.guard=guard
N=1680
def source():
    f=['PLAN.md','collect.py','independent.py','scores.py','extended_guard.py','measure.py','workload.py','external.json','eligibility.json','../population.json','../lock.json','../overnight/study.py','../overnight/check_timeout.py','../overnight/theory.py','../overnight/table-8-all-0.18.json']
    return {p:sha(D/p) for p in f}
def schedule(tag,master):
    length=len(study.pool)
    return dict(master=master,n=N,model=study.M,tag=tag,bindings=source(),
      indices=[random.Random(seed(master,'draw',i)).randrange(length) for i in range(N)])
def configure(tag):
    assert tag in ['goedel','external']
    study.M='goedel' if tag=='goedel' else 'deepseek'
    study.pool=read(D.parent/'population.json' if tag=='goedel' else D/'external.json')
def freeze():
    pins.check()
    assert not (D/'freeze.json').exists()
    s={'n':N,'critical':{},'files':source(),'charges':[8500,13500]}
    for a in (20,80):s['critical'][str(a)]=[critical(N,F(1,q),a) for q in (25,50)]
    for tag in ['goedel','external']:
        configure(tag)
        path=D/tag;path.mkdir()
        save_atomic(path/'schedule.json',schedule(tag,secrets.token_hex(32)))
        save_atomic(path/'tickets.json',[[secrets.randbelow(S),secrets.randbelow(S)] for _ in range(N)])
        s[tag]=[sha(path/f) for f in ['schedule.json','tickets.json']]
    save_atomic(D/'freeze.json',s)
    print('frozen',sha(D/'freeze.json'),s['critical'],flush=True)
def verify(tag):
    configure(tag)
    s=read(D/'freeze.json');path=D/tag
    p=read(path/'schedule.json')
    assert source()==s['files'] and s[tag]==[sha(path/f) for f in ['schedule.json','tickets.json']]
    assert p==schedule(tag,p['master'])
    return p
def make(dec,p,stage,tasks,hits):
    if stage not in ('early','earlyfirst','lateE'):
        return study.gen_batch(dec,p,'ref' if stage=='lateRef' else stage,tasks,hits)
    dec.timings.clear()
    cases=[arm_case(hits[i],seed(p['master'],'early',i,t),'E',t) for i,t in tasks]
    generate(dec,[(v,'E') for v in cases],stage)
    assert all(v['streams']['E'] for v in cases)
    return dict(cases=cases,timings=list(dec.timings))
def gpu(root,p):
    pins.check()
    s=read(D/'freeze.json')
    start=time.monotonic()
    dec=study.Decoder(study.M)
    prev=[];idx=0;work=0
    def run(stage,tasks,sz,hits,cost,limit):
        nonlocal idx,work
        work+=cost*len(tasks)
        if work>limit:
            save_atomic(root/'overrun.json',dict(stage=stage,request=work,limit=limit))
            raise RuntimeError('budget exceeded, abstain on affected claim')
        first=idx
        for b in stage_plan(stage,tasks,sz):
            raw=root/f'raw-{idx:04}.json'
            if not raw.exists():
                z=make(dec,p,stage,b['tasks'],hits)
                save_atomic(raw,dict(z,plan=sha(root/'schedule.json'),**b))
            d=read(raw)
            assert d['tasks']==b['tasks'] and d['stage']==stage and d['plan']==sha(root/'schedule.json')
            print('batch',idx,stage,len(b['tasks']),round(time.monotonic()-start),flush=True)
            idx+=1
        rows=[]
        for j in range(first,idx):
            while not (root/f'lean-{j:04}.json').exists():
                if list(root.glob('worker*.error')):raise RuntimeError('verification failure')
                time.sleep(2)
            rows.extend(fetch(root,j))
        prev.extend(rows)
        print('verified',stage,len(rows),'segments',study.split_guard(dec.cpu,prev),'work',work,'elapsed',round(time.monotonic()-start),flush=True)
        return rows
    a,b=s['charges']
    base=run('screen',list(range(N)),12,{},2.5,a)
    mixed={c['index']:c for c in base if screen_code(c) in [1,2,3]}
    y=run('ref',waves(mixed,999,1000,p),24,mixed,1,a)
    hits={c['index']:mixed[c['index']] for c in y if reference(c)==1}
    run('first',waves(hits,0,8,p),24,hits,2,a)
    save_atomic(root/'mid.json',dict(work=work,batches=idx))
    four={c['index']:c for c in base if screen_code(c)==4 and len(c['streams']['A'])>=2}
    e=run('early',waves(four,0,1,p),24,four,.75,b)
    byearly={v['index']:four[v['index']] for v in e if status(score('E',v))==0}
    refs=run('lateRef',waves(byearly,999,1000,p),24,byearly,1,b)
    later={c['index']:byearly[c['index']] for c in refs if reference(c)==1}
    run('earlyfirst',waves(hits,0,9,p),24,hits,.75,b)
    run('lateBST',waves(later,0,8,p),24,later,2,b)
    run('lateE',waves(later,1,9,p),24,later,.75,b)
    save_atomic(root/'done.json',dict(plan=sha(root/'schedule.json'),batches=idx,work=work,elapsed=time.monotonic()-start))
def launch(tag,who):
    root=D/tag;p=verify(tag)
    with (root/(who+'.lock')).open('a') as fp:
        fcntl.flock(fp,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:
            if who=='gpu':gpu(root,p)
            else:study.worker(root,int(who[6:]),3)
        except BaseException:
            (root/(who+'.error')).touch()
            raise
if __name__=='__main__':
    assert __debug__
    if sys.argv[1]=='freeze':freeze()
    else:launch(*sys.argv[1:])
