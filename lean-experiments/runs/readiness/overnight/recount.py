"""Reconstruct acquisition and the decision without collection, scoring or optimizer functions."""
import random,json,hashlib,csv,sys
from math import comb
from collections import Counter,defaultdict
from pathlib import Path
D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def key(*p):return int(hashlib.sha256(json.dumps(list(p)).encode()).hexdigest()[:32],16)
def C(n,k):return comb(n,k) if 0<=k<=n else 0
def verify(tab):
    # Count ordered binary strings directly in the monomial basis q^k (1-q)^(m-k) etc.
    # Elevating is polynomial multiplication by (q+1-q)^(rm-m) and its x analogue.
    import numpy as np
    t,r=tab['t'],tab['r']
    m,M=t+1,2*t+4
    res=np.zeros((m+1,M+1),dtype=object)
    for k,h in np.ndindex(res.shape):
        signed=2*(C(m-1,k-1)*C(M-1,h-1)-C(m,k)*C(M-3,h-3))
        trig=C(m-1,k-1)*(C(M,h)-C(M-4,h)-C(M-4,h-4))
        y=tab['values'][k*(M+1)+h]
        assert type(y)==int and 0<=y<=tab['scale']
        res[k,h]=trig*y-signed*tab['scale']
    def mult(n):return np.array([[C((r-1)*n,a-i) for i in range(n+1)] for a in range(r*n+1)],object)
    check=mult(m)@res@mult(M).T
    assert check.min()>=0
    print('polynomial check',check.size,'constraints',(check==0).sum(),'exact equalities')
def history():
    base=D.parent
    paths=list((base/'confirmation').glob('*/group-*.json'))+list((base/'deep_replay').rglob('block-*.json'))
    seen=set()
    for p in paths:
        for c in read(p)['cases']:
            for ss in c['streams'].values():
                for a in ss:
                    assert a['seed'] not in seen
                    seen.add(a['seed'])
    print('historical streams',len(seen))
    return seen
def recount(tag,seen):
    root=D/tag
    sched=read(root/'schedule.json');done=read(root/'done.json')
    assert sched['source']==sha(D/'study.py') and done['plan']==sha(root/'schedule.json')
    pop=read(D.parent/'population.json')
    assert len(pop)==1888
    n=sched['n'];master=sched['master']
    screens={};refs={};tapes=defaultdict(dict);found={};totals=Counter();counts=defaultdict(Counter)
    leads={};ss0=len(seen)
    assert len(list(root.glob('lean-*.json')))==len(list(root.glob('raw-*.json')))==done['batches']
    for j in range(done['batches']):
        f=root/f'raw-{j:04}.json'
        b=read(f);v=read(root/f'lean-{j:04}.json')
        assert sha(f)==v['raw'] and b['plan']==done['plan']
        stage=b['stage']
        w=counts[stage]
        for z in b['timings']:
            w['generated']+=z['generated']
            w['prefill']+=z['prefill']
            w['gpu_s']+=z['prefill_seconds']+z['decode_seconds']
            w['peak_bytes']=max(w['peak_bytes'],z['peak'])
        for c,y,task in zip(b['cases'],v['labels'],b['tasks'],strict=True):
            i=c['index'];k=key(master,'deepseek',i);t=c.get('t',-1)
            idx=random.Random(key(master,'draw',i)).randrange(len(pop))
            assert c['row']==pop[idx] and sched['indices'][i]==idx
            if stage=='screen':
                assert i==task==len(screens) and c['key']==k and c['fair']==key(k,'fair')%2 and c['swap']==bool(key(k,'swap')%2)
                assert c['fourth']['key']==key(k,'fourth') and c['prompt']==c['fourth']['prompt']
                screens[i]=c['ends']['A'][:128],{}
                assert set(y)==set('ASTUB' if tag=='dev' else 'ASTU')
            else:
                assert task==[i,t] and c['key']==key(master,'future',i,t) and not c['swap']
                assert set(y)==set('B' if stage=='ref' else 'BST')
                assert (t==999)==(stage=='ref')
                if stage!='ref':
                    assert t not in tapes[i]
                    tapes[i][t]={}
            w['cases']+=1
            for a,l in y.items():
                w['charge_x2']+=2 if a in 'AB' else 1
                u,arm=(c['fourth'],'S') if a=='U' else (c,a)
                tok=[] if a in 'AB' else screens[i][0].copy()
                role='R'+str(int((a=='B')^u['swap'])) if a in 'AB' else arm
                for z in u['streams'][arm]:
                    seed=key(u['key'],role,len(tok))
                    assert z['start']==len(tok) and z['seed']==seed and seed not in seen
                    seen.add(seed)
                    assert hashlib.sha256(str(u['prompt']+tok).encode()).hexdigest()==z['input_hash']
                    tok.extend(z['tokens'])
                assert tok==u['ends'][arm]
                status=l['status']
                if not l.get('absorbed'):
                    w['new_endpoints']+=1
                    w[status]+=1
                    w['judge_s']+=sum(l[q]['seconds'] for q in ['first','second'] if l.get(q))
                    if l.get('second'):
                        w['duplicate']+=1
                        w['mismatch']+=int(l['first']['status']!=l['second']['status'])
                    if status!='unknown':
                        assert l['first']['status']==status
                        if status=='solved':
                            assert l['second']['status']=='solved' and l['second']['body']==l['first']['body']
                            assert l['first']['verification']['audit']==l['second']['verification']['audit']
                        item=c['row']['problem_id'],tuple(tok)
                        w['repeats']+=int(item in found)
                        assert found.setdefault(item,status)==status
                else:
                    assert y['A']['status']==status and a in 'STU'
                    w['absorbed']+=1
                code=None if status=='unknown' else int(status!='solved')
                if stage=='screen' and a!='B':screens[i][1][a]=code
                elif stage in ('screen','ref'):
                    assert i not in refs
                    refs[i]=code
                else:tapes[i][t][a]=code
    assert len(screens)==n
    print(tag,done,'streams',len(seen)-ss0)
    for k,v in counts.items():
        totals.update(v)
        print(k,dict(v))
    print('sum excluding peak',{k:v for k,v in totals.items() if k!='peak_bytes'})
    (D/(tag+'-accounting.json')).write_text(json.dumps(dict(counts),indent=2))
    if tag=='test':
        s=read(D/'freeze.json')
        for p,h in s['sha256'].items():assert sha(D/p)==h,p
        tab=read(D/s['table']);verify(tab)
        tickets=read(root/'tickets.json')
        booked=list(csv.DictReader((D/'test-scores.csv').open()))
        assert n==s['n']==len(tickets)==len(booked)
        depth=s['t'];scale=tab['scale'];points=charge=0
    for i in range(n):
        y=screens[i][1]
        unknown=None in y.values()
        mixed=not unknown and len(set(y.values()))>1
        assert (i in refs)==(tag=='dev' or mixed)
        hit=mixed and refs[i]==1
        assert hit==bool(tapes[i])
        if hit:
            lead=1
            for j in range(16):
                z=tapes[i][j]
                if z['B']==None or (None in (z['S'],z['T']) and 0 not in (z['S'],z['T'])):
                    lead=None
                    break
                lead+=z['B']-int(z['S']==z['T']==1)
                if not lead:break
            assert set(tapes[i])==set(range(32 if lead else 16))
        if tag=='test':
            charge+=2.5+int(mixed)+2*depth*hit
            u=scale if unknown or (mixed and refs[i]==None) else 0
            if hit:
                rows=[tapes[i][j] for j in range(depth)]
                if any(None in d.values() for d in rows):u=scale
                else:
                    k=1+sum(d['B'] for d in rows)
                    h=sum(y.values())+sum(d['S']+d['T'] for d in rows)
                    u=tab['values'][k*(2*depth+5)+h]
            z=(2*u+scale-1-tickets[i])//scale
            assert u==int(booked[i]['raw']) and z==int(booked[i]['twice'])
            points+=[0,9,20][z]
    if tag=='test':
        out=read(D/'decision.json')
        assert charge==out['charge']<=s['primary'] and points==out['points'] and (points<=s['cut'])==out['certified']
        print('test recount passed',points,charge)
if __name__=='__main__':
    seen=history()
    for tag in sys.argv[1:]:recount(tag,seen)
