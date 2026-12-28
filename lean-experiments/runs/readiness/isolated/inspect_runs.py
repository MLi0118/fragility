"""Reconstruct selectors and prices independently, plus resource and sampling checks."""
from protocol import D,P,E,O,SET
import json,hashlib,math,random,itertools,csv,sys
from collections import Counter,defaultdict
from diagnostics import history,testperm
import numpy as np
from scipy.stats import kstest
from independent import sha,key,read
from functools import lru_cache
def past():
    seen=history()
    for tag in ('external','goedel'):
        for f in sorted((E/tag).glob('raw-*.json')):
            for c in read(f)['cases']:
                for u in [c]+([c['fourth']] if 'fourth' in c else []):
                    for stream in u['streams'].values():
                        for z in stream:
                            assert z['seed'] not in seen
                            seen.add(z['seed'])
    assert len(seen)==67587
    return seen
def choices(x):return (0,1) if x<0 else (x,)
def audit(tag,seen,partial=False):
    print(tag,len(seen),flush=True)
    root=D/tag
    p=read(root/'schedule.json');n=p['n'];m=p['master']
    pop=read(E/'external.json' if tag[1]=='m' or tag=='sd' else P/'population.json')
    if tag=='sd':
        ids=[i for i,c in enumerate(pop) if c['problem_id'] not in ['amc12a_2008_p25','amc12a_2020_p4']]
        assert len(ids)==240 and p['indices']==[ids[random.Random(key(m,'draw',i)).randrange(240)] for i in range(n)]
        assert n==4800 and p['model']=='deepseek' and p['cap']==34000
    else:
        assert p['indices']==[random.Random(key(m,'draw',i)).randrange(len(pop)) for i in range(n)]
        assert (p['model'],p['workload'],n,p['cap'])==SET[tag]
    digest=sha(root/'schedule.json')
    registry={};prior={}
    if tag!='gm':
        path=E/'fresh'/({'sd':'external','dm':'external','gw':'goedel','dw':'prior'}[tag]+'.jsonl')
        for line in path.open():
            a=json.loads(line);prior[a['key']]=a['out']['status']
    log=defaultdict(Counter);ledger=defaultdict(dict);orig={};starts={};fs={};traces={};us=[];tasks=defaultdict(list)
    eos={151643,151645} if tag[0]=='g' else {100001}
    for ix,path in enumerate(sorted(root.glob('raw-*.json'))):
        vp=root/f'lean-{ix:04}.json'
        if partial and not vp.exists():break
        assert path.name==f'raw-{ix:04}.json'
        b=read(path);labels=read(vp)
        stage=b['stage'];z=log[stage];tasks[stage]+=b['tasks']
        assert b['plan']==digest and labels['raw']==sha(path)
        unique={};tokens=0
        for r in b['timings']:
            assert r['batch']==12 and r['width']==512+r['start']
            z['tokens']+=r['generated'];z['slots']+=r['batch']*r['steps'];z['prefill']+=r['prefill']
            z['gpu_s']+=r['prefill_seconds']+r['decode_seconds'];z['peak']=max(z['peak'],r['peak'])
        for q,c,y in zip(b['tasks'],b['cases'],labels['labels'],strict=True):
            i=c['index'];t=c.get('t',-1);a0=key(m,p['model'],i)
            assert c['row']==pop[p['indices'][i]] and set(y)==set(c['route']+('U' if t==-1 else ''))
            if t==-1:
                assert q==i==len(orig) and c['key']==a0 and c['swap']==bool(key(a0,'swap')%2)
                assert c['fair']==key(a0,'fair')%2 and set(y)==set('ASTU')
                orig[i]=c
            else:
                assert c['key']==key(m,'probe',i,t) and not c['swap'] and q==[i,t]
                assert c['prompt']==orig[i]['prompt'] and c['ends']['A']==orig[i]['ends']['A'][:128]
            if t in ledger[i]:
                assert tag=='sd' and t==0 and stage=='complete' and not set(y)&set(ledger[i][t])
            ledger[i][t]={**ledger[i].get(t,{}),**{a:-1 if lab['status']=='unknown' else int(lab['status']!='solved') for a,lab in y.items()}}
            for a,lab in y.items():
                z['allowance']+=dict(A=1,B=1,E=.75,S=.5,T=.5,U=.5)[a]
                u,j=(c['fourth'],'S') if a=='U' else (c,a)
                if a=='U':assert u['key']==key(a0,'fourth') and u['prompt']==c['prompt']
                role='R'+str(int((j=='B')^u['swap'])) if j in 'AB' else j
                seq=[] if j in 'AB' else orig[i]['ends']['A'][:64 if a=='E' else 128]
                streams=u['streams'][j]
                for seg in streams:
                    seed=key(u['key'],role,len(seq))
                    assert seed==seg['seed'] and seed not in seen and seg['start']==len(seq)
                    seen.add(seed);z['segments']+=1
                    ident=hashlib.sha256(str(c['prompt']+seq).encode()).hexdigest()
                    assert seg['input_hash']==ident and 0<=seg['slot']<12
                    assert fs.setdefault(ident,seg['top20'])==seg['top20']
                    assert traces.setdefault((ident,tuple(seg['tokens'])),seg['trace'])==seg['trace']
                    ids,ls=seg['top20'];mass=np.cumsum(np.exp((np.array(ls)-ls[0])/.7))
                    last=mass.searchsorted(.95*mass[-1])
                    noise=np.random.default_rng(seed).random();us.append(noise)
                    assert ids[mass.searchsorted(noise*mass[last],side='right')]==seg['tokens'][0]
                    seq+=seg['tokens'];tokens+=len(seg['tokens'])
                assert seq==u['ends'][j] and not eos.intersection(seq[:-1]) and (len(seq)==256 or seq[-1] in eos)
                if not streams:
                    assert lab.get('absorbed') and j in 'ST' and seq==orig[i]['ends']['A']
                    assert ledger[i][t][a]==ledger[i][-1]['A']
                    z['absorbed']+=1;continue
                starts[i,t,a]=streams[0]['slot']
                code=lab['status']
                z['endpoints']+=1;z[code]+=1
                ident=hashlib.sha256(json.dumps([c['row']['statement'],seq]).encode()).hexdigest()
                if (i,ident) in unique:
                    assert unique[i,ident]==lab
                    continue
                unique[i,ident]=lab
                v,w=lab['first'],lab['second'];z['pairs']+=1
                z['judge_s']+=v['seconds']+w['seconds']
                z['disagree']+=int(v['status']!=w['status'])
                for check in (v,w):z['with_verification']+=int(bool(check.get('verification')))
                if code=='unknown':
                    z['unknown_pairs']+=1;continue
                assert code==v['status']==w['status']
                if code=='solved':
                    assert v['body']==w['body'] and v['verification']['audit']==w['verification']['audit']
                if ident in registry:
                    z['repeat']+=1
                    if registry[ident]!=code:
                        print('conflict',ident,i,t,a,registry[ident],code);z['conflict']+=1
                registry[ident]=code
                if prior.get(ident,'unknown')!='unknown':
                    z['prior_overlap']+=1;z['prior_conflict']+=int(prior[ident]!=code)
        assert len(unique)==labels['unique'] and tokens==sum(r['generated'] for r in b['timings'])
    if partial:print(dict(log));return
    end=read(root/'done.json')
    assert end['batches']==ix+1 and end['work']==sum(v['allowance'] for v in log.values())<=p['cap']
    assert set(orig)==set(range(n));assert tasks['screen']==list(range(n))
    if tag=='sd':
        from sd_audit import check
        count,pairs=check(ledger,orig,tasks,starts)
        out=dict(stages=dict(log),status=count,cumulative=len(seen),elapsed=end['elapsed'],uniform_ks_p=float(kstest(us,'uniform').pvalue),permutable=len(pairs))
        print(json.dumps(out))
        (D/'sd-accounting.json').write_text(json.dumps(out,indent=2))
        testperm(pairs,D/'sd-diagnostics.csv')
        assert not any(s['conflict'] or s['prior_conflict'] for s in log.values())
        return
    tickets=read(root/'tickets.json');r=read(D/(tag+'-results.json'))
    rows=list(csv.DictReader((D/(tag+'-results.csv')).open()))
    tables=[read(O/'table-8-all-0.18.json')['values'],read(D/'sliced-4.json')['scores']]
    pairs=[];price=Counter();refs=[];hits=[];status=Counter()
    for i in range(n):
        d=ledger[i];s=d[-1];x=orig[i]['ends']['A'];live=lambda j:len(x)>j
        status['terminal64']+=int(not live(64));status['terminal128']+=int(not live(128))
        status['original_success']+=int(s['A']==0);status['original_unknown']+=int(s['A']==-1)
        if any(s.values()):
            refs.append([i,0])
            assert set(d[0])==set('BE' if live(64) else 'B')
        else:assert len(d)==1
        js=set(sum(t) for t in itertools.product(*map(choices,s.values()))) if live(128) else {4*v for v in choices(s['A'])}
        def val(t,a):return d.get(t,{}).get(a,-1)
        def counts(arms):
            r={0}
            for t in range(1,9):
                for a in arms:r={v+w for v in r for w in choices(val(t,a))}
            return r
        candidates=[(j,e) for j in js for e in choices(val(0,'E')) if live(64) and val(0,'B')!=0 and (0<j<4 or j==4 and not e)]
        u=[0,0]
        if candidates:
            hits.extend([[i,t] for t in range(1,9)])
            assert sorted(d)==list(range(-1,9)) and all(set(d[t])==set('BEST') for t in range(1,9))
            for (j,e),k,h,l in itertools.product(candidates,counts('B'),counts('ST') if live(128) else {16},counts('E')):
                index=(k+1)*21+h+j
                if j<4:u[0]=max(u[0],tables[0][index])
                u[1]=max(u[1],tables[1][index*10+l+e])
            if all(v>=0 for row in d.values() for v in row.values()):
                pairs.append([[(val(t,a),starts.get((i,t,a),0)) for t in range(1,9) for a in arms] for arms in ['B','ST','E']])
        else:assert max(d)<=0
        for a,y,scale in zip(['mid','wide'],u,[10**7,10**8]):
            ticket=tickets[i][a];pr=(0,9,20)[(2*y+scale-1-ticket)//scale]
            assert y==int(rows[i][a]) and pr==int(rows[i][a+'_price'])
            price[a]+=pr
    for name,start,items in [('reference',0,refs),('replay',1,hits)]:
        random.Random(key(m,'order',start)).shuffle(items)
        assert tasks[name]==items
    assert all(r[k]['points']==t for k,t in price.items())
    out=dict(stages=dict(log),status=status,cumulative=len(seen),elapsed=end['elapsed'],uniform_ks_p=float(kstest(us,'uniform').pvalue),permutable=len(pairs))
    print(json.dumps(out));print(price)
    (D/(tag+'-accounting.json')).write_text(json.dumps(out,indent=2))
    testperm(pairs,D/(tag+'-diagnostics.csv'))
    assert not any(s['conflict'] or s['prior_conflict'] for s in log.values())
if __name__=='__main__':
    assert sha(D/'freeze.json')=='1e396c209b1ca232094ace5b3dfd5780ad2e4fb7a85c56c37dd1ad8731ffacad'
    seen=past()
    for tag in sys.argv[1:]:audit(tag,seen,'partial' in sys.argv) if tag in SET else None
