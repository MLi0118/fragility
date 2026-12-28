"""Rescore only completed pilot 128/256 endpoints, including all original failures."""
from report import *
from judge import Judge
def compare(m):
    p=HERE.parent/'validation_pilot'
    tests=[json.loads(l) for l in (HERE/f'{m}-regression.jsonl').read_text().splitlines()]
    assert len(tests)==(91 if m=='goedel' else 89)
    known={(v['pid'],tuple(v['tokens'])):v['status'] for v in tests}
    ref=read(p/'protocol.json')
    rows=[]
    path=HERE/f'{m}-rescored.jsonl'
    if path.exists():
        for l in path.read_text().splitlines():
            z=json.loads(l)
            known[z['pid'],tuple(z['tokens'])]=z['status']
    prior={r['pid']:r for r in csv.DictReader((p/'theorems.csv').open()) if r['model']==m and r['cut']=='128'}
    with Judge(m) as judge,path.open('a') as fp:
        for r in ref['cohort']:
            pid=r['problem_id']
            before=prior[pid]
            after={}
            for k in 'ABST':
                z=read(p/m/'raw'/f'{pid}-{k}128.json')
                key=pid,tuple(z['tokens'])
                if key not in known:
                    assert before[k+'_status']!='solved'
                    out=judge.check(r,z['tokens'])
                    known[key]=out['status']
                    print(json.dumps(dict(pid=pid,tokens=z['tokens'],**out)),file=fp,flush=True)
                after[k]=known[key]
            for cond,label in [('pilot',{k:before[k+'_status'] for k in 'ABST'}),('capped',after)]:
                y={k:int(label[k]=='solved') for k in 'ABST'}
                route,hit=trial(y,int(before['coin']))
                if cond=='pilot':assert hit==int(before['hit'])
                if any(label[k]=='unknown' for k in route):hit=1
                live=int(before['live'])
                rows.append(dict(model=m,pid=pid,condition=cond,**y,hit=hit,
                  restart=int(y['A'] or y['B']),fallback=int(y['A'] or ((y['S'] or y['T']) if live else y['B'])),
                  unknown=int('unknown' in label.values())))
    for cond in ('pilot','capped'):
        print(m,cond,{k:sum(x[k] for x in rows if x['condition']==cond) for k in 'A B S T hit restart fallback unknown'.split()},flush=True)
    return rows
if __name__=='__main__':
    data=compare('goedel')+compare('deepseek')
    save('old_pilot_limits.csv',data)
