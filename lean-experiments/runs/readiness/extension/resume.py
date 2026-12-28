"""Technical correction for a terminal midpoint reached after a live early checkpoint."""
import sys,copy
from functools import lru_cache
import collect as c
import study
D=c.D
@lru_cache(None)
def parent(i):
    z=study.fetch(D/'external',i//12)[i%12]
    assert z['index']==i and study.screen_code(z)==4
    assert 64<len(z['ends']['A'])<=128 and z['ends']['A'][-1]==100001
    assert z['outcomes']['A']['status'] not in ['solved','unknown']
    return z
def terminal(u):
    if u['route']!='BST' or u['streams']['S']:return None
    z=parent(u['index'])
    assert not u['streams']['T'] and u['row']==z['row']
    assert u['ends']['A']==u['ends']['S']==u['ends']['T']==z['ends']['A']
    return z['outcomes']['A']
def label(j,u):
    a=terminal(u)
    if a is None:return base_label(j,u)
    return dict(B=j.check(u['row'],u['ends']['B']),
                S=dict(status=a['status'],absorbed=True),T=dict(status=a['status'],absorbed=True))
def guard(cpu,cases):
    extra=[]
    for u in cases:
        a=terminal(u)
        if a is not None:u=dict(u,outcomes=dict(u['outcomes'],A=a))
        extra.append(u)
    return base_guard(cpu,extra)
base_label=study.label
base_guard=study.guard
if __name__=='__main__':
    assert __debug__
    study.label=label;study.guard=guard
    c.launch('external',sys.argv[1])
