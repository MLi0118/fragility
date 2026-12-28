"""Check real ordered development batches and corrupted copies without model calls."""
from run_study import *
from live import *
from copy import deepcopy
from types import SimpleNamespace

for m in sys.argv[1:] or ('deepseek','goedel'):
    plan=read(HERE/'dev.json')
    cpu=CPU(m)
    cases=sum([read(HERE/f'{m}-{j}-live.json')['cases'] for j in (0,12)],[])
    state=dict(master=plan['seed'],model=m,indices=list(range(24)))
    assert validate(cases,state,plan['rows'],SimpleNamespace(cpu=cpu))['result']=='continue'
    n=guard(cpu,cases)
    for k in ('seed','input_hash','top20','tokens','slot'):
        bad=deepcopy(cases)
        z=bad[0]['streams']['A'][0]
        if k=='tokens':z[k][0]=-1
        elif k=='top20':z[k][1][0]=float('nan')
        else:z[k]=-1
        try:guard(cpu,bad)
        except AssertionError:continue
        raise AssertionError('Missed corruption of '+k)
    print(m,n,'segments passed, all five negative checks rejected')
