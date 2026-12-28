from judge import *
import hashlib,re
def digest(b): return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_text())
def commit(f,data):
    data=json.dumps(data,ensure_ascii=False,indent=1)
    if f.exists():assert f.read_text()==data
    else:f.write_text(data)
if __name__=='__main__':
    pilot=HERE.parent/'validation_pilot'/'protocol.json'
    paths=[Path(p) for p in read(pilot)['excluded']]+[pilot,HERE.parent/'discovery/plan.json']
    used=set()
    for p in paths:used.update(re.findall(r'lean_workbook_(?:plus_)?[0-9]+',p.read_text()))
    src=HERE.parent/'phase3a/workbook/statements.json'
    assert digest(src.read_bytes())==read(pilot)['pool_sha']
    book=read(src)
    seen={r['template_sha'] for r in book if r['problem_id'] in used}
    cpus=[CPU(m) for m in ('goedel','deepseek')]
    def small(r):return max(len(c.ids(c.prompt(r['statement']))) for c in cpus)<=512
    def cohort(fold):
        for r in sorted(book,key=lambda r:digest(('prelaunch-v1/'+r['problem_id']).encode())):
            if r['fold']==fold and r['problem_id'] not in used and r['template_sha'] not in seen and small(r):
                seen.add(r['template_sha'])
                yield r
    dev=list(cohort(3))[:24]
    pool=list(cohort(4))
    assert len(dev)==24 and len(pool)>1000
    commit(HERE/'dev.json',dict(seed='readiness-paired-v1',rows=dev,excluded=list(map(str,paths)),population=len(pool),
                experiment='24 paired development cases per model. Fixed 256 horizon. Split fresh streams randomly. Live audit at 128, then complete counterfactuals and one extra ending at 64. Repeat same seeds under new neighbors.'))
    commit(HERE/'population.json',pool)
    print(len(dev),len(pool))
