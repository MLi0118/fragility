"""Ordered binary transcript likelihood with observed original EOS. No new trials."""
from pathlib import Path
import numpy as np
import json,csv,hashlib
from collections import Counter
from itertools import product
D=Path(__file__).resolve().parent
NAMES=['both','triple','split_pass','third_pass','coin_hit','confirmed_hit','split_T_pass','end_pass','end_fail']
def tables(model):
    f=D.parent/'confirmation'/model
    read=lambda p:json.loads(p.read_text())
    final=read(f/'result.json')
    cases=sum((read(p)['cases'] for p in sorted(f.glob('group-*.json'))),[])[:final['clean']+final['hits']]
    assert final['hits']==17 and sum(r['hit'] for r in cases)==17 and cases[-1]['hit']
    counts=np.zeros(9,int)
    missed=[]
    for r in cases:
        y={k:v['status']=='solved' for k,v in r['outcomes'].items()}
        if any(v['status']=='unknown' for v in r['outcomes'].values()):
            # Compose all paths compatible with the available verdicts, coin and live cut.
            assert len(r['ends']['A'])==256
            if r['route']=='AST':missed.append([1,3,5])
            elif r['route']=='AS':
                assert not y['A'] and not r['coin']
                missed.append([1,2,3,5,6])
            else:
                assert r['route']=='A' and r['coin']
                missed.append([0,1,2,3,4,5])
            continue
        if not r['streams']['S']:i=7 if y['A'] else 8
        elif y['A'] and y['S']:i=0
        elif not (y['A'] or y['S']):i=1 if not y['T'] else (3 if y['B'] else 5)
        elif y['B']:i=2
        elif r['coin']:i=4
        else:i=6 if y['T'] else 5
        assert r['hit']==int(i in (4,5))
        counts[i]+=1
    return counts, sorted(set(tuple(counts+np.bincount(c,minlength=9)) for c in product(*missed)))
def atoms(x,q,t):
    w=x*(1-x)
    return np.stack([(1-t)*(1-x)**2,(1-t)*x**3,2*w*(1-q),x*w*(1-q),1.5*q*w,
                     1.5*q*x*w,.5*q*(1-x)*w,t*(1-x),t*x,x*np.maximum(q-x*x,0)],axis=-1)
# Type has first atom u or terminal 0, second atom v or terminal 1.
def law(P):
    a,u,v,l,r=P.T
    x=u*(1-l);y=v*(1-r)+r
    q=a*x+(1-a)*y
    return a[:,None]*atoms(x,q,l)+(1-a)[:,None]*atoms(y,q,r)
def grid(n):
    z=np.linspace(0,1,n+1)
    return np.array([(a,u,v,l,r) for l,r in product(range(2),repeat=2)
        for u in ([0.] if l else z) for v in ([1.] if r else z)
        for a in z if u<=v],float)
if __name__=='__main__':
 for m in ('goedel','deepseek'):
    c,b=tables(m)
    print(m,c,len(b))
