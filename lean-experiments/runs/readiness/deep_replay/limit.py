"""Separate diagnostic, never modify official outcomes. Double just the heartbeat limit."""
import sys,json,time
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
import judge
from setup_dev import read
judge.OPTIONS=judge.OPTIONS.replace('50000','100000')
def run(m):
    hist=sum([read(f)['cases'] for f in sorted((D.parent/'confirmation'/m).glob('group-*.json'))],[])
    folder=D/m
    plan=read(folder/'plan.json')
    path=D/f'{m}-limits.jsonl'
    seen={}
    if path.exists():
        for line in path.read_text().splitlines():
            z=json.loads(line)
            seen[z['problem'],tuple(z['ids'])]=z['check']
    with judge.Judge(m) as worker,path.open('a') as log:
        for j in range(len(plan['blocks'])):
            file=folder/f'verdicts-{j:02}.json'
            while not file.exists():time.sleep(5)
            cases=read(folder/f'block-{j:02}.json')['cases']
            for c,v in zip(cases,read(file)['outcomes'],strict=True):
                row=hist[c['index']]['row']
                pid=row['problem_id']
                for arm in 'BST':
                    if v[arm]['status']!='resource_failure':continue
                    toks=c['ends'][arm]
                    key=(pid,tuple(toks))
                    if key in seen:continue
                    seen[key]=worker.check(row,toks)
                    print(json.dumps(dict(problem=pid,ids=toks,check=seen[key])),file=log,flush=True)
            print(m,j,len(seen),'unique rechecks',sum(z['status']=='solved' for z in seen.values()),'successes',flush=True)
if __name__=='__main__':
    run('goedel')
    run('deepseek')
