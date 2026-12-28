"""Prospective confirmation runner. No launch without a deliberate command."""
import argparse,fcntl,secrets,time,random
from pins import check,sha
from guard import guard
from policy import charge,decision,next_step
from setup_dev import HERE,read
from live import Decoder,Judge,make_trial,audit,save_atomic,SLOTS,seed

def indices(master,m,n):
    return [random.Random(seed(master,m,'statement',j)).randrange(n) for j in range(805)]

def schedule(spent,completed):
    remaining=3300-spent
    assert 0<=completed<805 and remaining>=3
    return min(SLOTS,805-completed,max(1,remaining//6))

def summarize(cases):
    hits=clean=spent=0
    result='continue'
    for j,c in enumerate(cases):
        assert j==c['index'] and c['cost']==charge(c['route'])
        spent+=c['cost']
        assert spent<=3300
        if c.get('partial'):
            assert j+1==len(cases) and result=='continue'
            result='inconclusive_budget'
        elif result=='continue':
            hits+=c['hit']
            clean+=1-c['hit']
            result=decision(hits,clean,spent)
    return dict(result=result,hits=hits,clean=clean,spent_half=spent,issued=len(cases))

def validate(cases,plan,pool,dec):
    for i,c in enumerate(cases):
        v=make_trial(dec.cpu,plan['master'],plan['model'],i,pool[plan['indices'][i]])
        assert all(c[k]==v[k] for k in ('index','key','row','swap','coin','prompt'))
        assert set(c['ends'])==set(c['outcomes'])==set(c['streams'])==set(c['route'])
        y={}
        for role in c['route']:
            assert next_step(y,c['coin'])==role
            status=c['outcomes'][role]['status']
            y[role]=None if status=='unknown' else int(status=='solved')
        if not c.get('partial'):assert next_step(y,c['coin'])==c['hit']
    return summarize(cases)

def run(m,folder):
    check()
    pool=read(HERE/'population.json')
    lock=sha(HERE/'lock.json')
    target=folder/'schedule.json'
    if not target.exists():
        if list(folder.glob('group-*')) or (folder/'pending.json').exists():raise ValueError('Missing schedule')
        master=secrets.token_hex(32)
        save_atomic(target,dict(master=master,model=m,lock=lock,indices=indices(master,m,len(pool))))
    plan=read(target)
    assert plan['lock']==lock and plan['model']==m and plan['indices']==indices(plan['master'],m,len(pool))
    if (folder/'pending.json').exists():
        raise RuntimeError('Interrupted group. Preserve ledger and inspect before any further calls.')
    dec=Decoder(m)
    prior=[]
    for file in sorted(folder.glob('group-*.json')):
        assert file.name==f'group-{len(prior):04}.json'
        d=read(file)
        assert d['schedule']==sha(target)
        prior.extend(d['cases'])
    guard(dec.cpu,prior)
    status=validate(prior,plan,pool,dec)
    with Judge(m) as judge:
        while status['result']=='continue':
            start=len(prior)
            n=schedule(status['spent_half'],start)
            group=[make_trial(dec.cpu,plan['master'],m,i,pool[plan['indices'][i]]) for i in range(start,start+n)]
            pending=folder/'pending.json'
            save_atomic(pending,dict(start=start,count=n,prior=status))
            clock=time.monotonic()
            dec.timings.clear()
            audit(dec,judge,group,available=3300-status['spent_half'])
            guard(dec.cpu,group)
            prior.extend(group)
            status=validate(prior,plan,pool,dec)
            save_atomic(folder/f'group-{start:04}.json',dict(schedule=sha(target),cases=group,
                        status=status,timings=dec.timings,seconds=time.monotonic()-clock))
            pending.unlink()
            print(status,flush=True)
    guard(dec.cpu,prior)
    save_atomic(folder/'result.json',status)

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Checks require Python assertions')
    parser=argparse.ArgumentParser()
    parser.add_argument('--launch-confirmation',choices=['goedel','deepseek'],required=True)
    model=parser.parse_args().launch_confirmation
    folder=HERE/'confirmation'/model
    if model=='deepseek' and not (folder.parent/'goedel'/'result.json').exists():
        raise ValueError('Run the primary study first')
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/'runner.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        run(model,folder)
