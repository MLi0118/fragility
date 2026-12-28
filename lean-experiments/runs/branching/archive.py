"""Read-only feasibility check of Phase 4 development verdicts. No new samples."""
import csv,json
from pathlib import Path
OUT=Path(__file__).resolve().parent
def audit(model):
    p=OUT.parent/'phase4'/model
    with (p/'episodes.csv').open() as f:
        data=[row for row in csv.DictReader(f) if row['arm']=='a' and row['t']=='768' and row['budget']=='768']
    repeats={z['pid']:z['keep'] for z in json.loads((p/'repeats.json').read_text())}
    assert len({r['pid'] for r in data})==len(data)==240
    assert {r['pid'] for r in data if int(r['live'])}==set(repeats)
    for cohort in ['workbook','valid','combined']:
        rows=[r for r in data if cohort in (r['split'],'combined')]
        event=both_live=nonterminal=0
        for z in rows:
            pid=z['pid']
            first=int(z['long'])
            if first:continue
            ref=int(z['full_restart'])
            if pid not in repeats:
                end=int(z['long_tokens'])
                verdict=json.loads((p/'verified'/pid/f'a_{end}.json').read_text())
                assert end<=768 and verdict['stopped'] and verdict['status']!='solved'
                continue
            nonterminal+=1
            if ref:continue
            both_live+=1
            assert repeats[pid][0]==first
            event+=int(any(repeats[pid][1:]))
        yield dict(model=model,cohort=cohort,N=len(rows),live_at_cut=sum(int(z['live']) for z in rows),
                   failed_at_end_and_live=nonterminal,also_restart_failed=both_live,exclusive=event,
                   rate=event/len(rows))
with (OUT/'archive.csv').open('w',newline='') as out:
    rows=[row for name in ['goedel','deepseek'] for row in audit(name)]
    w=csv.DictWriter(out,fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
