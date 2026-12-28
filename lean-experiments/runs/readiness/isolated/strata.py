"""Fixed test on the original workload, using a sharp analytic envelope on a fixed stratum."""
from protocol import *
import math,fcntl,os
from functools import lru_cache
from calibrate import numeric,certified
from math import comb
TAG='sd';R=D/TAG
omit={'amc12a_2008_p25','amc12a_2020_p4'}
N=4800
cap=F(158954,10**6)
p0=(F(242,50)-2*cap)/240
def design(master):
    pool=population('dm');ids=[i for i,row in enumerate(pool) if row['problem_id'] not in omit]
    assert len(pool)==242 and len(ids)==240
    return dict(master=master,n=N,tag=TAG,model='deepseek',cap=34000,
        indices=[random.Random(key(master,'draw',i)).choice(ids) for i in range(N)])
def sources():
    return {**bindings(),**{p:sha(D/p) for p in ['strata.py','strata_report.py','STRATA.md','ceiling.py','depth16.json',
         'extended_fit.py','dm-results.csv','dm-results.json','freeze.json']}}
def verified(tag):
    assert tag==TAG
    d=read(D/'strata-lock.json')
    assert sources()==d['files']
    assert [sha(R/p) for p in ['schedule.json','tickets.json']]==d['draws']
    p=read(R/'schedule.json');assert design(p['master'])==p
    return p
def lock():
    assert not R.exists() and not (D/'strata-lock.json').exists()
    import pins
    pins.check()
    from strata_report import check
    check()
    d=dict(files=sources(),cuts={})
    for t,den in [(8,80),(16,40)]:
        a,b=0,2000
        while b>a+1:
            i=(a+b)//2
            if den*numeric(N,i,float(p0))<1:a=i
            else:b=i
        assert den*certified(N,a,p0)<=1<den*certified(N,b,p0,False)
        print(t,a,float(p0),flush=True);d['cuts'][str(t)]=a
    R.mkdir()
    save(R/'schedule.json',design(secrets.token_hex(32)))
    save(R/'tickets.json',[secrets.randbelow(10**8) for _ in range(N)])
    d['draws']=[sha(R/p) for p in ['schedule.json','tickets.json']]
    save(D/'strata-lock.json',d)
    print('strata lock',sha(D/'strata-lock.json'),flush=True)
def route(state):
    s,l,m=state
    if not l or not any(u!=0 for u in s):return ''
    return 'B' if m and any(0<j<4 for j in rangeof(s)) else 'E'
def next_arm(state,arm,v):
    if arm=='E':return '' if v==1 else 'B'
    return '' if v==0 else 'E'
def gpu():
    import pins,study
    from generate_study import generate
    from extended_guard import guard
    p=verified(TAG);pins.check()
    study.M=p['model'];study.pool=population('dm')
    start=time.monotonic();dec=study.Decoder(p['model'])
    prior=[];idx=0;work=0;base=[];jobs={}
    def stage(name,tasks,size,price):
        nonlocal idx,work
        work+=price
        if work>p['cap']:
            save(R/'overrun.json',dict(stage=name,work=work))
            raise RuntimeError('cap exceeded')
        first=idx
        for block in study.stage_plan(name,tasks,size):
            raw=R/f'raw-{idx:04}.json'
            if not raw.exists():
                if (R/'verifier.error').exists():raise RuntimeError('worker error')
                data=generate(dec,p,block,base,jobs)
                save(raw,dict(data,**block,plan=sha(R/'schedule.json')))
            check=read(raw)
            assert check['plan']==sha(R/'schedule.json') and check['stage']==name and check['tasks']==block['tasks']
            print('generated',idx,name,len(block['tasks']),round(time.monotonic()-start),flush=True)
            idx+=1
        rows=[]
        for j in range(first,idx):
            while not (R/f'lean-{j:04}.json').exists():
                if (R/'verifier.error').exists():raise RuntimeError('worker error')
                time.sleep(2)
            rows+=study.fetch(R,j)
        for c in rows:
            if name=='replay' and not c['streams']['S']:
                z=base[c['index']]
                assert c['ends']['A']==z['ends']['A'] and not c['streams']['T']
                c['outcomes']['A']=z['outcomes']['A']
        prior.extend(rows)
        n=guard(dec.cpu,prior+[z['fourth'] for z in prior if 'fourth' in z])
        print('verified',name,len(rows),n,work,round(time.monotonic()-start),flush=True)
        return rows
    base=stage('screen',list(range(N)),12,2.5*N)
    states=[screening(c) for c in base]
    ref=[{} for _ in states]
    jobs={i:route(s) for i,s in enumerate(states) if route(s)}
    for name in ['gate','complete']:
        cases=stage(name,study.waves(sorted(jobs),0,1,p),24,sum(1 if a=='B' else .75 for a in jobs.values()))
        more={}
        for c in cases:
            i=c['index'];a=c['route'];v=verdict(c['outcomes'][a])
            ref[i][a]=v
            if name=='gate':
                r=next_arm(states[i],a,v)
                if r:more[i]=r
        jobs=more
    flags=[i for i,r in enumerate(ref) if set(r)==set('BE') and eligible(*states[i],r['B'],r['E'])]
    stage('replay',study.waves(flags,1,17,p),24,44*len(flags))
    save(R/'done.json',dict(batches=idx,plan=sha(R/'schedule.json'),work=work,elapsed=time.monotonic()-start))
if __name__=='__main__':
    assert __debug__
    mode=sys.argv[1]
    if mode=='lock':lock()
    elif mode in ['gpu','verifier']:
        with (R/(mode+'.lock')).open('a') as fp:
            fcntl.flock(fp,fcntl.LOCK_EX|fcntl.LOCK_NB)
            try:
                if mode=='gpu':gpu()
                else:
                    assert os.environ['LEAN_NUM_THREADS']=='1'
                    import isolate
                    isolate.verify=verified
                    isolate.run(TAG)
            except BaseException:
                (R/(mode+'.error')).touch()
                raise
    else:raise ValueError(mode)
