"""One fixed-sample DeepSeek study. Keep selection, randomization and analysis auditable."""
from data import *
from optimize import verify
import secrets,sys,fcntl
R=D/'test'
def bind(spec):
    sources=['study.py','check_timeout.py','confirm.py','test.md','data.py','theory.py','optimize.py',
             'compare.py','forecast.py','../lock.json','../population.json','../design2/multilevel/plan4.json',
             spec['table'],'test/schedule.json','test/tickets.json','dev/done.json','dev-comparison.csv','dev-designs.csv']
    return {s:sha(D/s) for s in sources}
def freeze(n,t,budget,total):
    import study,pins
    pins.check()
    assert n>=480 and t in (4,8,12,16) and not R.exists()
    spec=dict(n=n,t=t,primary=budget,total=total,a=20,b=9,alpha='.05',margin='.02',table=f'table-{t}-all-0.18.json')
    c=cutoff(n,20,9)
    for d in [c,c+1]:
        num,den,j=exact(n,20,9,d)
        print('C',d,num/den,j,flush=True)
        assert (20*num<=den)==(c==d)
    spec['cut']=c
    tab=read(D/spec['table'])
    assert not verify(tab) and tab['t']==t and tab['mode']=='all'
    R.mkdir()
    study.save_atomic(R/'schedule.json',study.schedule(secrets.token_hex(32),n,'test'))
    study.save_atomic(R/'tickets.json',[secrets.randbelow(tab['scale']) for _ in range(n)])
    spec['sha256']=bind(spec)
    study.save_atomic(D/'freeze.json',spec)
    print('freeze sha256',sha(D/'freeze.json'))
def plan():
    spec=read(D/'freeze.json')
    assert bind(spec)==spec['sha256']
    return spec
def execute(p,base,run):
    from study import screen_code,waves,reference,active
    s=plan()
    n,t=s['n'],s['t']
    assert p==read(R/'schedule.json') and n==p['n']==len(base)
    refs={c['index']:c for c in base if screen_code(c) in (1,2,3)}
    work=2.5*n+len(refs)
    assert work<=s['primary'],'primary cap exceeded, abstain'
    y=run('ref',waves(refs,999,1000,p),24,refs)
    hits={z['index']:refs[z['index']] for z in y if reference(z)==1}
    work+=2*t*len(hits)
    assert work<=s['primary'],'primary cap exceeded, abstain'
    first=run('first',waves(hits,0,t,p),24,hits)
    if t<16:
        work+=2*(16-t)*len(hits)
        if work>s['total']:return
        first=first+run('rest',waves(hits,t,16,p),24,hits)
    ids=[i for i in hits if active([c for c in first if c['index']==i])]
    if work+32*len(ids)<=s['total']:run('tail',waves(ids,16,32,p),24,hits)
def primary():
    s=plan()
    ds=records('test')
    tab=read(D/s['table']);assert not verify(tab)
    scale=tab['scale'];n,t=s['n'],s['t']
    tickets=read(R/'tickets.json')
    assert len(ds)==n==len(tickets)
    work=2.5*n
    rows=[]
    for i,d in enumerate(ds):
        assert d['i']==i
        work+=int(d['k'] in [1,2,3])
        f=flag(d,'all')
        kh=None
        if f==1:
            work+=2*t
            kh=counts(d,t)
        u=scale*int(f==-1 or (f==1 and kh is None))
        if kh is not None:u=tab['values'][kh[0]*(2*t+5)+kh[1]]
        assert 0<=tickets[i]<scale
        z=int(tickets[i]<2*u)+int(tickets[i]+scale<2*u)
        rows.append(dict(index=i,pid=d['pid'],trigger=f,counts=kh,raw=u,ticket=tickets[i],twice=z,points=[0,s['b'],s['a']][z]))
    assert work<=s['primary']
    total=sum(d['points'] for d in rows)
    num,den,j=exact(n,s['a'],s['b'],total)
    assert (total<=s['cut'])==(20*num<=den)
    out=dict(n=n,t=t,charge=work,triggers=sum(d['trigger']==1 for d in rows),
             unresolved=sum(d['trigger']==-1 or (d['trigger']==1 and d['counts'] is None) for d in rows),
             ones=sum(d['twice']==2 for d in rows),halves=sum(d['twice']==1 for d in rows),
             unrounded_mean=sum(d['raw'] for d in rows)/scale/n,points=total,cut=s['cut'],p_bound=num/den,
             worst_j=j,certified=(20*num<=den))
    print(out)
    save('test-scores.csv',rows)
    (D/'decision.json').write_text(json.dumps(out,indent=2))
def start(who):
    import study
    from check_timeout import LongJudge
    study.Judge=LongJudge
    s=plan()
    with (R/(who+'.lock')).open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:
            if who=='gpu':study.run_gpu(R,'test',s['n'])
            else:study.worker(R,int(who[6:]),3)
        except BaseException:
            (R/(who+'.error')).touch()
            raise
if __name__=='__main__':
    assert __debug__
    cmd=sys.argv[1]
    if cmd=='freeze':freeze(*map(int,sys.argv[2:]))
    elif cmd=='primary':primary()
    elif cmd=='check':print(plan())
    else:start(cmd)
