"""Secondary accounting and independent checks. Run after the frozen recount."""
from progress import base,read
import csv,sys,math,hashlib
from pathlib import Path
from collections import Counter
from scipy.stats import binom,beta
out=Path(__file__).resolve().parent

def write(name,rows):
    with (out/name).open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def evaluate(m):
    folder=base/'confirmation'/m
    schedule=read(folder/'schedule.json')
    summary=read(folder/'result.json')
    assert not (folder/'pending.json').exists()
    assert schedule['lock']==digest(base/'lock.json')
    pool=read(base/'population.json')
    eos=set(read(base.parent/'validation_pilot'/m/'env.json')['eos'])
    groups=[read(p) for p in sorted(folder.glob('group-*.json'))]
    rows=[]; timed=Counter(); cost=0
    for group in groups:
        assert group['schedule']==digest(folder/'schedule.json')
        timed['elapsed_s']+=group['seconds']
        for b in group['timings']:
            assert b['batch']==12 and b['width']==512+b['start']
            for k in ['generated','prefill','prefill_seconds','decode_seconds']:timed[k]+=b[k]
            timed['padded_positions']+=b['batch']*b['steps']
        for c in group['cases']:
            i=c['index']; row=c['row']
            assert i==len(rows) and row==pool[schedule['indices'][i]]
            z=c['outcomes']
            assert set(z)==set(c['route']) and len(z)==len(c['route'])
            cost+=sum(2 if a in 'AB' else 1 for a in z)
            tokens=sum(len(seg['tokens']) for g in c['streams'].values() for seg in g)
            original=c['ends']['A']
            live=len(original)>=128 and original[127] not in eos
            for arm,v in z.items():
                if v.get('absorbed'):
                    assert not live and arm in 'ST' and v['status']==z['A']['status']
                    continue
                timed['checks']+=1
                for key in ('first','second'):
                    if v.get(key):timed['verification_s']+=v[key]['seconds']
                if v.get('second'):timed['rechecks']+=1
                if v['status']=='solved':
                    assert v['first']['status']==v['second']['status']=='solved'
                    for r in ('first','second'):
                        audit=v[r]['verification']['audit']
                        assert row['problem_id'] in audit[0]['data'] and 'sorryAx' not in str(audit)
                    timed['verified_successes']+=1
                if v['status']=='resource_failure':timed['resource_failures']+=1
            a,s,t,b=[z.get(k,{}).get('status','skipped') for k in 'ASTB']
            unknown=any(v['status']=='unknown' for v in z.values())
            partial=c.get('partial',False)
            hit=c.get('hit',None)
            typ='no_hit'
            if partial:typ='partial'
            elif unknown:
                assert hit==1
                typ='unresolved'
            elif hit:
                assert b!='solved' and b!='skipped'
                if a=='solved':typ='split_original_passed'
                elif s=='solved':typ='split_original_failed'
                else:
                    assert t=='solved'
                    typ='third_ending_recovered'
            # After A fails, S is always seen and T is seen exactly when needed
            # to know if either suffix passes. B is observed on every such recovery.
            eligible=int(live and a not in ('solved','unknown'))
            recovery=exclusive=None
            if not partial:
                if a=='solved' or not live:recovery=0
                elif a!='unknown' and s!='unknown':
                    if s=='solved':recovery=1
                    elif t not in ('unknown','skipped'):recovery=int(t=='solved')
                if recovery==0:exclusive=0
                elif recovery==1:
                    assert b!='skipped'
                    if b!='unknown':exclusive=int(b!='solved')
            rows.append(dict(model=m,index=i,pid=row['problem_id'],route=c['route'],A=a,S=s,T=t,B=b,live=int(live),eligible=eligible,
                unknown=int(unknown),hit=hit,kind=typ,charged_half=c['cost'],tokens=tokens,suffix_recovery=recovery,exclusive=exclusive,
                counted=int(i<summary['hits']+summary['clean'])))
        assert cost==group['status']['spent_half'] and len(rows)==group['status']['issued']
    assert summary==groups[-1]['status'] and cost<=3300
    assert sum(r['tokens'] for r in rows)==timed['generated']
    used=[r for r in rows if r['counted']]
    hits=sum(r['hit'] for r in used)
    clean=len(used)-hits
    assert (hits,clean)==(summary['hits'],summary['clean'])
    assert all(sum(r['hit']==v for r in used[:-1])<bound for v,bound in [(0,789),(1,17)])
    assert (summary['result']=='certified')==(clean==789)
    assert (summary['result']=='inconclusive_hits')==(hits==17)
    probs={}
    # Valid one-sided upper bound with the fixed clean target. For failure,
    # the design provides no upper limit smaller than the trivial one here.
    if clean==789:
        pi_u=beta.isf(.05,hits+1,789)/1.5
        probs.update(p_ideal_bound=binom.cdf(hits,789+hits,1.5*.020032),upper_pi=pi_u,upper_G=pi_u-4*pi_u**3)
    def count(k):return sum(r[k] or 0 for r in used)
    s=dict(model=m,**summary,ordered=len(used),distinct=len({r['pid'] for r in used}),live=count('live'),eligible=count('eligible'),
           original_solved=sum(r['A']=='solved' for r in used),first_sibling_solved=sum(r['S']=='solved' for r in used),
           original_censored=sum(r['A']=='censored' for r in used),unknown=count('unknown'),
           suffix_recovered=count('suffix_recovery'),exclusive=count('exclusive'),
           suffix_unknown=sum(r['suffix_recovery'] is None for r in used),exclusive_unknown=sum(r['exclusive'] is None for r in used),
           calls=sum(len(r['route']) for r in rows),charged=cost/2,**timed,**probs)
    for route in ('AS','ASB','AST','ASBT','ASTB'):s[route]=sum(r['route']==route for r in used)
    for typ in ('split_original_passed','split_original_failed','third_ending_recovered','unresolved'):s[typ]=sum(r['kind']==typ for r in used)
    assert s['split_original_passed']+s['split_original_failed']+s['third_ending_recovered']+s['unresolved']==hits
    write(m+'-draws.csv',rows)
    write(m+'-summary.csv',[s])
    print(s)
    return s
if __name__=='__main__':
    for model in sys.argv[1:] or ['goedel','deepseek']:evaluate(model)
