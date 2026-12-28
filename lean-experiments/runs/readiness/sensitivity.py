"""Lean-only development sensitivity. No additional inference."""
import judge,time
from judge import *
from setup_dev import read
def evaluate(m,idx):
    file=HERE/f'{m}-{idx}-full.json'
    target=HERE/f'{m}-{idx}-sensitivity.json'
    if target.exists():return
    for _ in range(900):
        if file.exists():break
        time.sleep(1)
    if not file.exists():raise RuntimeError(file)
    data=read(file)['cases']
    res=[]
    with Judge(m) as j, Judge(m) as old:
        for c in data:
            judge.OPTIONS=OPTIONS
            b=c['ends']['B']
            v=c['outcomes']['B'] if len(b)<=192 else j.check(c['row'],b[:192],True)
            out=dict(index=c['index'],short=v,original_limit={})
            judge.OPTIONS=''
            for k,z in dict(c['outcomes'],short=v).items():
                if z['status'] in ('resource_failure','unknown') and 'absorbed' not in z:
                    tokens=c['ends'][k] if k!='short' else b[:192]
                    out['original_limit'][k]=old.check(c['row'],tokens)
            res.append(out)
    target.write_text(json.dumps(res))
    print(m,idx,'short fresh and cap sensitivity finished',flush=True)
for m in ('deepseek','goedel'):
    for idx in (0,12):evaluate(m,idx)
