import hashlib,json,re
from pathlib import Path
out=Path(__file__).resolve().parent
root=out.parents[1]
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
src=root/'runs/phase3a/workbook/statements.json'
assert digest(src.read_text())==json.loads((root/'runs/phase3a/artifacts.json').read_text())['hashes']['workbook/statements.json']
pool=json.loads(src.read_text())
prior=[root/'runs'/f/'protocol.json' for f in ['phase3b','phase3c','phase4']]
prior+=[root/'runs/aware/plan.json',root/'runs/transfer_lab/plan.json',root/'runs/transfer_lab/targets.json']
prior+=[p for p in (Path.home()/'william_restart_dec21').glob('*/config.json')]
used=set()
for path in prior:used.update(re.findall('lean_workbook_(?:plus_)?[0-9]+',path.read_text()))
seen={x['template_sha'] for x in pool if x['problem_id'] in used}
salt='restart-validation-20261225-v1/'
rows=[]
for r in sorted(pool,key=lambda r:digest(salt+r['problem_id'])):
    if r['fold']!=3 or r['problem_id'] in used or r['template_sha'] in seen:continue
    rows.append(r)
    seen.add(r['template_sha'])
    if len(rows)==50:break
assert len(rows)==50
models=['goedel','deepseek']
jobs=['A0','B0','A128','B128','S128','T128','A256','B256','S256','T256','A512','B512','A768','B768','S768','T768']
seeds={m:{r['problem_id']:{j:int(digest(salt+m+'/'+r['problem_id']+'/'+j)[:32],16) for j in jobs+['coin128','coin256','coin768']} for r in rows} for m in models}
assert len({v for b in seeds.values() for d in b.values() for v in d.values()})==1900
obj=dict(salt=salt,models=models,cohort=rows,excluded=[str(x) for x in prior],pool_sha=digest(src.read_text()),seeds=seeds,
   design=['Development only. Same 50 previously unused fold 3 IDs on each model. No replacements.',
     'BF16 GPU segmented fresh A and reference B. All continuations rebuild exact input IDs, separate RNG per segment. Same Phase 4 prompts. Temperature .7, top 20 then top p .95.',
     'Full diagnostic blocks at cut/horizon 128/256, 256/512, 768/1536. Prefix segments shared across horizons. Reuse is paired, never pool as extra independent samples. EOS absorbing.',
     'A original, S and T siblings of A even after success, B independent. Score original staged event, sibling-first 1.5 multiplier including coin, and direct retry policies. Replay costs use fixed caps. Extra completions for validation are charged separately.',
     'Recheck every successful endpoint and sampled failures. Treat worker errors separately. No formal certification or post-hoc selection.'])
data=json.dumps(obj,indent=1,ensure_ascii=False)
dest=out/'protocol.json'
if dest.exists():assert dest.read_text()==data
else:dest.write_text(data)
print(len(rows),len(used),digest(data))
