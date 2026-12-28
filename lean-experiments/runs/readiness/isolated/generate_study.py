"""Generate without ever executing model-generated text. Verification runs separately."""
from protocol import *
import fcntl
import study,pins
from extended_guard import guard
def generate(dec,p,block,base,jobs):
    name=block['stage']
    if name=='screen':return study.gen_batch(dec,p,'screen',block['tasks'],{})
    dec.timings.clear()
    cases=[]
    for i,t in block['tasks']:
        route=jobs[i] if t==0 else 'BEST'
        c=study.arm_case(base[i],key(p['master'],'probe',i,t),route,t)
        cases.append(c)
    study.generate(dec,[(c,a) for a in 'BEST' for c in cases if a in c['route']],name)
    return dict(cases=cases,timings=list(dec.timings))
def run(tag):
    p=verify(tag);root=D/tag
    pins.check()
    study.M=p['model'];study.pool=population(tag)
    start=time.monotonic();dec=study.Decoder(p['model'])
    prior=[];idx=0;work=0
    base=[];jobs={}
    def stage(name,tasks,size,price):
        nonlocal idx,work
        work+=price
        if work>p['cap']:
            save(root/'overrun.json',dict(stage=name,work=work))
            raise RuntimeError('cap exceeded, abstain')
        first=idx
        for block in study.stage_plan(name,tasks,size):
            raw=root/f'raw-{idx:04}.json'
            if not raw.exists():
                if (root/'verifier.error').exists():raise RuntimeError('verifier stopped')
                data=generate(dec,p,block,base,jobs)
                save(raw,dict(data,**block,plan=sha(root/'schedule.json')))
            check=read(raw)
            assert check['plan']==sha(root/'schedule.json') and check['stage']==name and check['tasks']==block['tasks']
            print('generated',idx,name,len(block['tasks']),round(time.monotonic()-start),flush=True)
            idx+=1
        cases=[]
        for j in range(first,idx):
            while not (root/f'lean-{j:04}.json').exists():
                if (root/'verifier.error').exists():raise RuntimeError('verifier stopped')
                time.sleep(2)
            cases+=study.fetch(root,j)
        for c in cases:
            if name=='replay' and not c['streams']['S']:
                z=base[c['index']]
                assert c['ends']['A']==z['ends']['A'] and not c['streams']['T']
                c['outcomes']['A']=z['outcomes']['A']
        prior.extend(cases)
        n=guard(dec.cpu,prior+[z['fourth'] for z in prior if 'fourth' in z])
        print('verified',name,len(cases),'segments',n,'cost',work,'elapsed',round(time.monotonic()-start),flush=True)
        return cases
    base=stage('screen',list(range(p['n'])),12,2.5*p['n'])
    for c in base:
        route=requests(*screening(c))
        if route:jobs[c['index']]=route
    y=stage('reference',study.waves(jobs,0,1,p),24,sum(1+.75*int('E' in r) for r in jobs.values()))
    hits=[]
    for c in y:
        i=c['index'];b=verdict(c['outcomes']['B']);e=verdict(c['outcomes']['E']) if 'E' in c['route'] else None
        if eligible(*screening(base[i]),b,e):hits.append(i)
    stage('replay',study.waves(sorted(hits),1,9,p),24,22*len(hits))
    save(root/'done.json',dict(batches=idx,plan=sha(root/'schedule.json'),work=work,elapsed=time.monotonic()-start))
if __name__=='__main__':
    assert __debug__
    tag=sys.argv[1];root=D/tag
    with (root/'gpu.lock').open('a') as fp:
        fcntl.flock(fp,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:run(tag)
        except BaseException:
            (root/'gpu.error').touch()
            raise
