"""Read only complete group files. No inference or changes to the schedule."""
from pathlib import Path
import sys,json
from collections import Counter
base=Path(__file__).resolve().parent.parent
def read(p):return json.loads(p.read_text())
def preview(m):
    path=base/'confirmation'/m
    groups=[read(p) for p in sorted(path.glob('group-*.json'))]
    if not groups:print(m,'no finished groups');return
    status=groups[-1]['status']
    raw=[c for g in groups for c in g['cases']]
    cases=raw[:status['hits']+status['clean']]
    assert len(raw)==status['issued'] and sum(c['hit'] for c in cases)==status['hits']
    assert sum(c['cost'] for c in raw)==status['spent_half']
    assert [c['index'] for c in raw]==list(range(len(raw)))
    faults=[c for c in cases if any(v['status']=='unknown' for v in c['outcomes'].values())]
    assert all(c['hit'] for c in faults)
    wall=sum(g['seconds'] for g in groups)
    print(m,status,'unknown',len(faults),'seconds',round(wall),'s/draw',round(wall/len(raw),2),'eligible',sum(bool(c['streams'].get('S')) and c['outcomes']['A']['status']!='solved' for c in cases),'routes',dict(Counter(c['route'] for c in cases)))
if __name__=='__main__':
    for m in sys.argv[1:] or ('goedel','deepseek'):preview(m)
