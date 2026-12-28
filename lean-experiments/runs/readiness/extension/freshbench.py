from issues import *
import sys,time,os
sys.path.insert(0,str(D.parent/'overnight'))
from check_timeout import LongJudge
g=examples()
sample=[(key,ls) for key,ls in g.items() if len(set(l[-1]['status'] for l in ls)-{'unknown'})>1]
for (p,tok),ls in sample:
    with LongJudge('deepseek') as j:
        v=j.check(ls[0][0],list(tok),duplicate=True)
        print(p,[(u['status'],u['seconds']) for u in (v['first'],v['second'])],flush=True)
