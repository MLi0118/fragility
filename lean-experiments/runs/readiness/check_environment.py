"""No inference. Verify sampling frame provenance, CLI import dependencies and development checks."""
import re
from setup_dev import *
from collections import Counter

book=read(HERE.parent/'phase3a/workbook/statements.json')
dev=read(HERE/'dev.json')
pool=read(HERE/'population.json')
assert len(pool)==1888 and len(dev['rows'])==24
byid={x['problem_id']:x for x in book}
assert len(byid)==len(book)
assert all(r['fold']==4 for r in pool)
assert all(r['fold']==3 for r in dev['rows'])
current=pool+dev['rows']
assert all(byid[r['problem_id']]==r for r in current)
paths=set(Path(p) for p in dev['excluded'])
paths.update(p for p in HERE.parent.glob('*/*.json') if re.search(r'plan|manifest|protocol|targets',p.name))
used=set()
for p in paths:
    used.update(re.findall('lean_workbook_(?:plus_)?[0-9]+',p.read_text()))
assert not used.intersection(r['problem_id'] for r in current)
seen={byid[i]['template_sha'] for i in used if i in byid}
assert not seen.intersection(r['template_sha'] for r in current)
print('manifest files',len(paths),'prior Workbook identifiers',len(used),'dev',len(dev['rows']),'pool',len(pool))
for m in ('goedel','deepseek'):
    cpu=CPU(m)
    lengths=[len(cpu.ids(cpu.prompt(r['statement']))) for r in current]
    assert max(lengths)<=512
    print(m,'prompt range',min(lengths),max(lengths))
    trials=[json.loads(line) for line in (HERE/f'{m}-regression.jsonl').read_text().splitlines()]
    assert len(trials)==(91 if m=='goedel' else 89)
    assert all(r['status']==r['first']['status']==r['second']['status']!='unknown' for r in trials)
    print(m,Counter((v['prior'],v['status']) for v in trials))
print('all screening and regression checks passed')
