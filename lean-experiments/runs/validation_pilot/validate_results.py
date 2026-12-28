"""Read-only final consistency checks on the finished pilot."""
from analyze import *
import re
from xml.etree import ElementTree

def rows(f):
    with (out/(f+'.csv')).open() as fp:
        return list(csv.DictReader(fp))

for link in re.findall(r'\]\(([^)]+)\)',(out/'REPORT.md').read_text()):
    assert (out/link).is_file(),link
ElementTree.parse(out/'opportunities.svg')
assert len(rows('theorems'))==len(rows('paths'))==300
assert len(rows('streams'))==38
assert len(rows('controls'))==11
assert len(rows('audit'))==248 and all(a['same']==a['proof_ok']=='True' for a in rows('audit'))
assert sum(a['status']=='solved' for a in rows('audit'))==175
for m in plan['models']:
    for f in (out/m/'verified').glob('*.json'):
        v=read(f)
        if v['status']=='solved':
            assert v['pid'] in v['verification']['audit'][0]['data']
            assert 'sorryAx' not in str(v['verification']['audit'])
    for t in cuts:
        rr=[r for r in rows('paths') if int(r['cut'])==t and r['model']==m]
        assert len(set(a['pid'] for a in rr))==len(rr)==50
        baseline=alternative=count=0
        for a in rr:
            first,second,s,u,term=map(int,[a[k] for k in ('a','b','s','t','terminal_by_cut')])
            baseline+=first or second
            alternative+=first or (second if term else s or u)
            count+=int(not first and not term)
        [r]=[r for r in rows('fallback') if int(r['cut'])==t and r['model']==m]
        assert (baseline,alternative,count)==tuple(int(r[k]) for k in ('solved_restart','solved_fallback','eligible'))
paths=rows('path_regression')
assert len(paths)==12
print('fixed-shape forced positions',sum(int(r['positions']) for r in paths),'unequal',sum(int(r['unequal_law']) for r in paths))
print('verified all six paired tables, rechecks, audit IDs, figure, and links')
