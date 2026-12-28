"""Exercise collection and both score paths without touching production schedules or models."""
import tempfile,sys
from pathlib import Path
import collect as c
import measure as m
from independent import read,sha
import json
from copy import deepcopy
D=c.D
frozen=read(D/'freeze.json')
import study as s
class Toy:
    cpu=None
    def __init__(self,*a):self.timings=[]
def synth(dec,p,stage,tasks,hits):
    # Generate records conforming only to the routing and score schema.
    out=[]
    for task in tasks:
        i,t=(task,-1) if type(task)==int else task
        route='AST' if stage=='screen' else 'B' if stage in ('ref','lateRef') else 'BST' if stage in ('first','lateBST') else 'E'
        a=dict(index=i,t=t,route=route,row=s.pool[p['indices'][i]],ends={'A':[i]*128},streams={})
        for arm in route:
            a['streams'][arm]=[dict(seed=s.seed('toy',stage,i,t,arm,j)) for j in range(2 if arm=='A' and i%20!=2 else 1)]
        if stage=='screen':
            a['fourth']=dict(streams={'S':[dict(seed=s.seed('toyfour',i))]})
        out.append(a)
    return dict(cases=out,timings=[])
def put(file,data):
    c0(file,data)
    if not file.name.startswith('raw'):return
    labels=[];stage=data['stage']
    for z in data['cases']:
        i=z['index']%20
        if stage=='screen':vals=dict(zip('ASTU',([0]*4 if i==0 else [1]*4 if i in [1,2,6,7,8,9] else [-1,0,0,1] if i==3 else [1,0,0,1])))
        elif stage in ('ref','lateRef'):vals={'B':-1 if i in (4,7) else 0 if i==5 else 1}
        elif stage in ('first','lateBST'):vals={'B':1,'S':-1 if i in (8,10) else 1,'T':1}
        else:vals={'E':-1 if i in (6,11) else int(i==9)}
        labels.append({k:dict(status={-1:'unknown',1:'failed',0:'solved'}[u]) for k,u in vals.items()})
    c0(file.with_name(file.name.replace('raw','lean')),dict(labels=labels,raw=sha(file)))
c0=c.save_atomic
s.Decoder=Toy;s.split_guard=lambda *a:0;c.pins.check=lambda:None;c.make=synth;c.save_atomic=put
m.bound=lambda *a:(1,0);m.upper=lambda *a:100
for tag in ['goedel','external']:
    c.D=D
    p=c.verify(tag)
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        c.D=m.D=tmp
        folder=tmp/tag;folder.mkdir()
        spec=deepcopy(frozen)
        spec['files']={};spec['charges']=[100000,100000]
        c0(tmp/'freeze.json',spec)
        c0(folder/'schedule.json',p)
        for name in ['schedule.json','tickets.json']:(folder/name).write_bytes((D/tag/name).read_bytes())
        c.gpu(folder,p)
        m.read=lambda f:s.pool if f.name in ('population.json','external.json') else read(f)
        m.measure(tag)
        a=read(tmp/(tag+'-result.json'))
        assert a['mid']['unknown']==252 and a['wide']['unknown']==588
print('toy branch routing and missingness checks passed')
