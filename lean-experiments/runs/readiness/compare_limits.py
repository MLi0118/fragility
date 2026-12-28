import judge
from judge import *
d=HERE.parent/'validation_pilot'
rows={r['problem_id']:r for r in json.loads((d/'protocol.json').read_text())['cohort']}
judge.OPTIONS=OPTIONS.replace('50000','100000')
with Judge('goedel') as j, (HERE/'stress100.jsonl').open('w') as f:
    for line in (HERE/'goedel-regression.jsonl').read_text().splitlines()[:50]:
        x=json.loads(line)
        if x['status']=='solved':continue
        z=j.check(rows[x['pid']],x['tokens'],True)
        print(json.dumps(dict(pid=x['pid'],prior=x['prior'],**z)),file=f,flush=True)
        print(x['pid'],x['prior'],z['status'],round(z['first']['seconds'],3),flush=True)
