"""Development only. Change capped verdicts on recorded strings and trace selection changes."""
from forecast import *
from collections import Counter
def calls():
    for f in sorted((D/'dev').glob('lean-*.json')):
        b=read(f.with_name(f.name.replace('lean','raw')))
        for c,v in zip(b['cases'],read(f)['labels'],strict=True):
            for a,z in v.items():
                if z['status'] not in ('resource_failure','unknown'):continue
                toks=c['fourth']['ends']['S'] if a=='U' else c['ends'][a]
                yield c['row'],toks,c['index'],c.get('t',-1),a,z['status']
def alternate():
    from check_timeout import judge,LongJudge
    judge.OPTIONS=judge.OPTIONS.replace('50000','100000')
    assert '100000' in judge.OPTIONS
    path=D/'dev-limit.jsonl'
    seen={}
    if path.exists():
        for line in path.read_text().splitlines():
            z=json.loads(line)
            seen[z['problem'],tuple(z['ids'])]=z['check']
    with LongJudge('deepseek') as worker,path.open('a') as log:
        for row,toks,*rest in calls():
            key=row['problem_id'],tuple(toks)
            if key in seen:continue
            seen[key]=worker.check(row,toks)
            print(json.dumps(dict(problem=key[0],ids=toks,check=seen[key])),file=log,flush=True)
            print('changed cap',len(seen),Counter(z['status'] for z in seen.values()),flush=True)
def inspect():
    alt={}
    for line in (D/'dev-limit.jsonl').read_text().splitlines():
        z=json.loads(line)
        alt[z['problem'],tuple(z['ids'])]=z['check']
    ds=records('dev')
    cnt=Counter()
    for row,tok,i,t,a,old in calls():
        d=ds[i]
        z=alt[row['problem_id'],tuple(tok)]
        b=fail(z)
        cnt['screen' if t<0 else 'replay',old,z['status']]+=1
        if t>=0:d['tape'][t]['BST'.index(a)]=b
        elif a=='B':d['b']=b
        else:d['ends']['ASTU'.index(a)]=b
    print(cnt)
    for d in ds:d['k']=-1 if -1 in d['ends'] else sum(d['ends'])
    stats(ds)
    print('unconditional A,B,S,T,U solved',[sum(d['b']==0 if a=='B' else d['ends']['ASTU'.index(a)]==0 for d in ds) for a in 'ABSTU'])
    print('flag changes',Counter((flag(d,'all'),flag(e,'all')) for d,e in zip(records('dev'),ds)))
    unmeasured=[d for d in ds if flag(d,'all')==1 and not d['tape']]
    for d in unmeasured:d['tape']={j:[-1]*3 for j in range(16)}
    s=empirical(ds,8,'all','0.18')
    print('missing new tapes',len(unmeasured),'worst proxy',50*s.mean(),'best by crediting zero to unobserved or unknown',50*sum(v for d,v in zip(ds,s) if flag(d,'all')==1 and counts(d,8)!=None)/len(ds))
if __name__=='__main__':
    if sys.argv[1:]==['collect']:alternate()
    inspect()
