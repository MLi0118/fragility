"""Read completed development artifacts only. Independent path and label reconstruction."""
import json,csv,sys,hashlib,math
from collections import Counter
from pathlib import Path
import numpy as np
from scipy.stats import binomtest
from itertools import combinations
from setup_dev import HERE,read,digest,CPU
def save(name,rows):
    with (HERE/name).open('w') as f:
        wr=csv.DictWriter(f,fieldnames=rows[0].keys())
        wr.writeheader()
        wr.writerows(rows)
def trial(y,coin):
    a,b,s,t=[y[k] for k in 'ABST']
    if a and s:return 'AS',0
    if not (a or s):return ('ASTB',int(not b)) if t else ('AST',0)
    if b or coin:return 'ASB',int(not b)
    return 'ASBT',int(not t)

def key(*parts):return int(hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:32],16)
def first(z):
    i,x=z['top20']
    weights=[math.exp((v-x[0])/.7) for v in x]
    j=next(k for k in range(1,21) if sum(weights[:k])>=.95*sum(weights))
    probs={k:v/sum(weights[:j]) for k,v in zip(i,weights[:j])}
    u=np.random.Generator(np.random.PCG64(z['seed'])).random()
    assert i[next(k for k in range(j) if sum(weights[:k+1])>u*sum(weights[:j]))]==z['tokens'][0]
    return probs
def check_case(c,m,plan,extra,cpu):
    pid=c['row']['problem_id']
    assert c['row']==plan['rows'][c['index']]
    prompt=cpu.ids(cpu.prompt(c['row']['statement']))
    assert prompt==c['prompt'] and len(prompt)<=512
    base=key(plan['seed'],m,c['index'])
    assert c['key']==base and c['swap']==bool(key(base,'swap')%2) and c['coin']==bool(key(base,'coin')%4)
    a=c['ends']['A']
    laws={}
    labels={}
    seeds=[]
    statuses=Counter()
    for arm in 'ABSTE':
        start={'A':0,'B':0,'S':128,'T':128,'E':64}[arm]
        tokens=a[:start]
        for z in c['streams'][arm]:
            t=z['start']
            name=('R'+str(int((arm=='B')!=c['swap']))) if arm in 'AB' else arm
            assert z['seed']==key(base,name,t)
            seeds.append(z['seed'])
            assert t==start and len(tokens)==t and not set(tokens).intersection(cpu.eos)
            assert digest(str(prompt+tokens).encode())==z['input_hash']
            law=first(z)
            laws.setdefault(z['input_hash'],[]).append(law)
            start={0:64,64:128,128:256}[t]
            tokens.extend(z['tokens'])
            assert t<len(tokens)<=start and (len(tokens)==start or tokens[-1] in cpu.eos)
        assert tokens==c['ends'][arm] and (len(tokens)==256 or tokens[-1] in cpu.eos)
        assert not set(tokens[:-1]).intersection(cpu.eos)
        v=c['outcomes'][arm]
        if 'absorbed' in v:
            assert tokens==a and v['status']==c['outcomes']['A']['status']
        else:
            statuses[v['status']]+=1
            assert v['second'] and v['first']['status']==v['second']['status']==v['status']
            if v['status']=='solved':
                assert v['first']['body']==v['second']['body']
                assert v['first']['verification']['audit']==v['second']['verification']['audit']
        labels[arm]=int(v['status']=='solved')
    assert not statuses['unknown']
    assert trial(labels,c['coin'])==(c['route'],c['hit'])
    assert c['cost']==sum(1+(a in 'AB') for a in c['route'])
    assert extra['index']==c['index'] and extra['short']['status']!='unknown'
    labels['short']=int(extra['short']['status']=='solved')
    dist=[x==y for g in laws.values() for x,y in combinations(g,2)]
    assert all(dist)
    live=lambda t:int(len(a)>=t and a[t-1] not in cpu.eos)
    assert live(128)<=live(64)
    row=dict(model=m,index=c['index'],pid=pid,swap=int(c['swap']),live64=live(64),live128=live(128),
          **labels,route=c['route'],hit=c['hit'],cost=c['cost']/2,law_pairs=len(dist),
          verified=sum(statuses.values()),resource=counts(statuses),changed_limit=sum(v['status']=='solved' for v in extra['original_limit'].values()),
          missing_limit=sum(v['status']=='unknown' for v in extra['original_limit'].values()))
    return row,seeds
def counts(st):return st['resource_failure']
def main():
    plan=read(HERE/'dev.json')
    rows=[]; summary=[]; metrics=[];seeds=[]
    for m in sys.argv[1:] or ['deepseek','goedel']:
        cpu=CPU(m)
        rr=[]; paths=[]
        for j in [0,12]:
            stem=HERE/f'{m}-{j}'
            full=read(Path(str(stem)+'-full.json'))
            live=read(Path(str(stem)+'-live.json'))
            sensitivity=read(Path(str(stem)+'-sensitivity.json'))
            for x,c,ex in zip(live['cases'],full['cases'],sensitivity,strict=True):
                assert set(x['outcomes'])==set(x['route'])
                for k,v in x.items():
                    if k in ('streams','ends','outcomes'):
                        assert all(c[k][a]==y for a,y in v.items())
                    else:assert v==c[k]
                r,s=check_case(c,m,plan,ex,cpu)
                rr.append(r);seeds+=s
                paths.extend((c['index'],arm,z['start'],len(z['tokens'])) for arm in x['route'] for z in x['streams'][arm])
        replay=read(HERE/f'{m}-replay.json')
        matches=replay['results']
        assert sorted(paths)==sorted((z['index'],z['role'],z['start'],z['n']) for z in matches)
        assert all(z['same_tokens'] and z['same_scores'] and z['same_input'] for z in matches)
        assert len(rr)==24
        assert len(set(seeds))==len(seeds)
        assert all(z['batch']==12 and z['width']==512+z['start'] for z in replay['timings'])
        rows+=rr
        for t,b in [(64,'B'),(64,'short'),(128,'B')]:
            def policy(r):
                if not r['live'+str(t)]:return r[b]
                return r['E'] if t==64 else max(r['S'],r['T'])
            eligible=[r for r in rr if not r['A'] and r['live'+str(t)]]
            u=sum(r[b]>policy(r) for r in eligible)
            v=sum(r[b]<policy(r) for r in eligible)
            summary.append(dict(model=m,cut=t,restart_allowance=256 if b=='B' else 192,eligible=len(eligible),
                 restart=sum(r['A'] or r[b] for r in rr),fallback=sum(r['A'] or policy(r) for r in rr),
                 restart_only=u,reuse_only=v,paired_p=binomtest(u,u+v).pvalue if u+v else 1.))
        i=sum(r['A']>r['B'] for r in rr)
        j=sum(r['A']<r['B'] for r in rr)
        total=lambda k:sum(r[k] for r in rr)
        times=replay['timings']
        audit=[r for r in times if r['label'].startswith('audit')]
        other=[r for r in times if r['label']=='counterfactual']
        metrics.append(dict(model=m,swapped=total('swap'),A=total('A'),B=total('B'),a_only=i,b_only=j,
              paired_p=binomtest(i,i+j).pvalue if i+j else 1.,hits=total('hit'),cost=total('cost'),calls=sum(len(r['route']) for r in rr),
              verified_twice=total('verified'),resource=total('resource'),restored=total('changed_limit'),unresolved_old=total('missing_limit'),
              pairs=total('law_pairs'),paths=len(paths),new_slot=sum(z['slot']!=z['new_slot'] for z in matches),
              positions=sum(z['n'] for z in matches),live_generated=sum(z['generated'] for z in audit),extra_generated=sum(z['generated'] for z in other),
              audit_prefill=sum(z['prefill'] for z in audit),prefill_s=sum(z['prefill_seconds'] for z in audit),decode_s=sum(z['decode_seconds'] for z in audit)))
        print(metrics[-1]);print(summary[-3:])
    if len(rows)==48:
        save('paired.csv',summary);save('metrics.csv',metrics);save('details.csv',rows)
if __name__=='__main__':main()
