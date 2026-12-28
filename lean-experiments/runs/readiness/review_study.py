"""Read-only independent decision and budget recount. No model loads or generation."""
import argparse,json
from collections import Counter
from types import SimpleNamespace
from run_study import HERE,sha,read,indices,schedule,validate,guard
from judge import CPU
def review(model):
    folder=HERE/'confirmation'/model
    schedule_file=folder/'schedule.json'
    if not schedule_file.exists():return {'model':model,'state':'unlaunched'}
    pool=read(HERE/'population.json')
    plan=read(schedule_file)
    assert plan['lock']==sha(HERE/'lock.json') and plan['model']==model
    assert plan['indices']==indices(plan['master'],model,len(pool))
    if (folder/'pending.json').exists():raise ValueError('Group in flight or interrupted')
    dec=SimpleNamespace(cpu=CPU(model))
    cases=[]
    hits=clean=spent=unknown=0
    state='continue'
    times=Counter()
    for path in sorted(folder.glob('group-*.json')):
        assert state=='continue' and path.name==f'group-{len(cases):04}.json'
        group=read(path)
        assert len(group['cases'])==schedule(spent,len(cases))
        assert group['schedule']==sha(schedule_file)
        times['elapsed_seconds']+=group['seconds']
        for batch in group['timings']:
            assert batch['batch']==12 and batch['width']==512+batch['start']
            for k in ('generated','prefill','prefill_seconds','decode_seconds'):times[k]+=batch[k]
        for c in group['cases']:
            price=len(c['route'])+sum(arm in 'AB' for arm in c['route'])
            assert price==c['cost']
            spent+=price
            cases.append(c)
            if state!='continue':continue
            if c.get('partial'):
                assert spent>=3299 and len(group['cases'])==1
                state='inconclusive_budget'
                continue
            result=c['outcomes']
            solved=lambda a:result[a]['status']=='solved'
            if any(v['status']=='unknown' for v in result.values()):
                unknown+=1
                hit=True
            elif solved('A')==solved('S'):
                hit=not solved('A') and solved('T') and not solved('B')
            else:
                hit=not solved('B') and (c['coin'] or not solved('T'))
            assert hit==c['hit']
            hits+=int(hit)
            clean+=int(not hit)
            if clean==789:state='certified'
            elif hits==17:state='inconclusive_hits'
            elif spent>3297:state='inconclusive_budget'
        assert group['status']==dict(result=state,hits=hits,clean=clean,spent_half=spent,issued=len(cases))
    assert spent<=3300 and len(cases)<=805
    guard(dec.cpu,cases)
    saved=validate(cases,plan,pool,dec)
    if (folder/'result.json').exists():assert saved==read(folder/'result.json')
    elif state!='continue':raise ValueError('Missing final integrity check')
    accounted=cases[:clean+hits]
    eligible=sum(len(c['ends']['A'])>=128 and c['ends']['A'][127] not in dec.cpu.eos and
                 c['outcomes']['A']['status'] not in ('solved','unknown') for c in accounted)
    return dict(model=model,**saved,charged=spent/2,unknown=unknown,eligible=eligible,
                unique_ids=len(set(c['row']['problem_id'] for c in accounted)),
                routes=Counter(c['route'] for c in accounted),**times)

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Requires assertions')
    primary=review('goedel')
    second=review('deepseek')
    print(json.dumps(dict(primary=primary,replication=second,
        replication_confirmatory=primary.get('result')=='certified' and second.get('result')=='certified'),indent=2))
