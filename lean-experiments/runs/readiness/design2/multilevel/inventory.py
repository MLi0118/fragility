from worlds import *
rows=[]
for model in ('goedel','deepseek'):
    p=D.parents[1]/'confirmation'/model
    status=json.loads((p/'result.json').read_text())
    cases=sum([json.loads(g.read_text())['cases'] for g in sorted(p.glob('group-*.json'))],[])[:status['hits']+status['clean']]
    hits=[r for r in cases if r['hit'] and all(o['status']!='unknown' for o in r['outcomes'].values())]
    def overlaps(r):
        others=[z for z in cases if z['index']!=r['index'] and z['prompt']==r['prompt']]
        return (bool(others), any(z['ends']['A'][:128]==r['ends']['A'][:128] for z in others),
                any(v[:128]==r['ends']['A'][:128] for z in others for v in z['ends'].values()))
    pairs=np.array([overlaps(r) for r in hits])
    rows.append(dict(model=model,draws=len(cases),flags=len(hits),other_prompt_match=pairs[:,0].sum(),other_A_match=pairs[:,1].sum(),any_other_prefix_match=pairs[:,2].sum()))
save('inventory.csv',rows)
