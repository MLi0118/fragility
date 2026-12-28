"""Guard sampler lineage and judge each endpoint with the frozen capped Lean evaluator."""
from collect import *
from guard import guard
from judge import Judge
from collections import Counter

def validate(m,folder,hits,prior,plan,cpu,files):
    assert json.loads(json.dumps(schedule(m,hits,plan['master'])))==plan
    merged=[]
    for j,file in enumerate(files):
        raw=read(folder/f'block-{j:02}.json')
        assert raw['plan']==sha(folder/'plan.json')
        labels=read(file)
        assert labels['block']==sha(folder/f'block-{j:02}.json')
        for (i,t),c,v in zip(plan['blocks'][j],raw['cases'],labels['outcomes'],strict=True):
            expected=build(hits,m,plan['master'],i,t)
            assert all(c[k]==expected[k] for k in ['index','key','t','swap','prompt','route'])
            assert c['ends']['A']==expected['ends']['A']
            assert set(c['streams'])==set(v)==set('BST')
            for a in 'BST':
                z=v[a]
                assert z['second'] is not None or (z['status']!='solved' and t!=0)
                if z['second'] and z['second']['status']!=z['first']['status']:assert z['status']=='unknown'
            merged.append(dict(c,row=hits[i]['row'],outcomes=v))
    n=guard(cpu,prior+merged)
    return n,len(merged)

def verify(m):
    folder=D/m
    hits,prior=originals(m)
    plan=read(folder/'plan.json')
    files=[]
    counts=Counter()
    start=time.monotonic()
    with Judge(m) as judge:
        for j,block in enumerate(plan['blocks']):
            raw=folder/f'block-{j:02}.json'
            while not raw.exists():time.sleep(3)
            d=read(raw)
            file=folder/f'verdicts-{j:02}.json'
            if not file.exists():
                results=[]
                for (i,t),c in zip(block,d['cases'],strict=True):
                    assert (i,t)==(c['index'],c['t'])
                    assert hits[i]['ends']['A'][:128]==c['ends']['A']
                    v={a:judge.check(hits[i]['row'],c['ends'][a],duplicate=(t==0)) for a in 'BST'}
                    results.append(v)
                save_atomic(file,dict(block=sha(raw),outcomes=results))
            counts.update(z['status'] for v in read(file)['outcomes'] for z in v.values())
            files.append(file)
            n,size=validate(m,folder,hits,prior,plan,judge.cpu,files)
            print(m,j,'comparisons',size,'endpoints',sum(counts.values()),'outcomes',counts,'unique streams including history',n,flush=True)
    while not (folder/'generated.json').exists():time.sleep(2)
    q=read(folder/'repeat.json')['cases'][0]
    src=next(c for c in read(folder/'block-00.json')['cases'] if (c['index'],c['t'])==(q['index'],q['t']))
    match(q,src,'BST')
    assert all(z['slot']==0 for a in 'BST' for z in q['streams'][a])
    assert all(z['slot']!=0 for a in 'BST' for z in src['streams'][a])
    assert len(read(folder/'old.json')['cases'])==len(hits)
    for c in read(folder/'old.json')['cases']:match(c,hits[c['index']],'AS')
    assert size==len(hits)*16+3*16+96
    save_atomic(folder/'verified.json',dict(comparisons=size,counts=counts,streams=n,elapsed=time.monotonic()-start,
                files={p.name:sha(p) for p in sorted(folder.glob('*.json')) if p.name!='verified.json'}))
    print(m,'verified',flush=True)
if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    verify(sys.argv[1])
