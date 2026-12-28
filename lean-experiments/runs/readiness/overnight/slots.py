"""Probe a possible batch-position effect without drawing any extra observations."""
import sys,json,hashlib,copy
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def blocks(tag,which):
    s=read(D/'freeze.json')
    for f in sorted((D/tag).glob('raw-*.json')):
        b=read(f)
        if b['stage'] not in which:continue
        v=read(f.with_name(f.name.replace('raw','lean')))
        assert sha(f)==v['raw']
        for c,y in zip(b['cases'],v['labels'],strict=True):
            yield c,y['B']['status']
def tail():
    rng=np.random.default_rng(243497)
    joint=np.zeros(100000)
    for tag in ['dev','test']:
        data={}
        for c,v in blocks(tag,['tail']):
            assert v!='unknown'
            data.setdefault(c['index'],{})[c['t']]=(c['streams']['B'][0]['slot'],int(v!='solved'))
        out=np.zeros(100000)
        for i in sorted(data):
            slots,y=np.array([data[i][j] for j in range(16,32)]).T
            # exact centering multiplied by 16
            y=16*y-y.sum()
            out[0]+=slots@y
            out[1:]+=y[rng.random((99999,16)).argsort(axis=1)]@slots
        joint+=out
        print(tag,len(data)*16,out[0]/16,out.std()/16,np.mean(out>=out[0]))
    print('joint',joint[0]/16,joint.std()/16,np.mean(joint>=joint[0]))
def repack():
    import study
    import confirm
    assert confirm.plan()['n']==1680
    src=[c for c,v in blocks('test',['ref','first'])]
    n=len(src);assert n==710
    slot=np.array([c['streams']['B'][0]['slot'] for c in src])
    dist=abs(slot[None,:]-np.arange(n)[:,None]%12)
    _,order=linear_sum_assignment(np.random.default_rng(357831).random(dist.shape)+1e4*(dist<3))
    assert (dist[np.arange(n),order]>=3).all()
    dec=study.Decoder('deepseek')
    segments=changed=0
    rows=[]
    for start in range(0,n,12):
        ids=order[start:start+12]
        batch=[copy.deepcopy(src[j]) for j in ids]
        for c in batch:
            c['streams'].clear()
            c['ends'].pop('B')
        study.generate(dec,[(c,'B') for c in batch],'slot-control')
        for j,c in zip(ids,batch):
            orig=src[j]
            assert c['ends']['B']==orig['ends']['B']
            for s,v in zip(orig['streams']['B'],c['streams']['B'],strict=True):
                segments+=1
                changed+=s['slot']!=v['slot']
                assert {a:b for a,b in s.items() if a!='slot'}=={a:b for a,b in v.items() if a!='slot'}
                rows.append([c['index'],c['t'],s['start'],s['slot'],v['slot'],v['trace']])
            assert abs(orig['streams']['B'][0]['slot']-c['streams']['B'][0]['slot'])>=3
        print('identical paths',start+len(batch),'segments',segments,'different slots',changed,flush=True)
    study.save_atomic(D/'slot-repack.json',dict(n=n,segments=segments,changed=changed,rows=rows,timings=dec.timings))
if __name__=='__main__':
    if sys.argv[1]=='tail':tail()
    else:repack()
