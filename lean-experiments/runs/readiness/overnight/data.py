"""Read-only summaries. Endpoint missingness always charges a retained flag."""
from pathlib import Path
import hashlib,csv,json
from theory import *
D=Path(__file__).resolve().parent
def read(path):return json.loads(path.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,rows):
    with (D/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader();w.writerows(rows)
def fail(v):return -1 if v['status']=='unknown' else int(v['status']!='solved')
def records(tag,partial=False):
    root=D/tag
    blocks=sorted(root.glob('lean-*.json'))
    h=sha(root/'schedule.json')
    if not partial:
        done=read(root/'done.json')
        assert done['plan']==h and len(blocks)==done['batches']
    out={}
    for f in blocks:
        z=read(f)
        raw=f.with_name(f.name.replace('lean','raw'))
        assert z['raw']==sha(raw)
        b=read(raw)
        assert b['plan']==h
        for c,v in zip(b['cases'],z['labels'],strict=True):
            i=c['index']
            d=out.setdefault(i,dict(i=i,tape={}))
            if b['stage']=='screen':
                y=[fail(v[a]) for a in 'ASTU']
                d.update(pid=c['row']['problem_id'],coin=c['fair'],k=sum(y) if min(y)>=0 else -1,
                         ends=y,absorbed=not c['streams']['S'])
            if b['stage'] in ['ref','screen']:
                if 'B' in v:d['b']=fail(v['B'])
            else:
                assert c['t'] not in d['tape']
                d['tape'][c['t']]=[fail(v[a]) for a in 'BST']
    return [d for i,d in sorted(out.items())]
def flag(d,mode):
    k=d['k']
    if k==-1:return -1
    if k in [0,4] or (mode=='thin' and k==1 and not d['coin']):return 0
    return d['b']
def path(d,depth=32):
    lead=1
    for i in range(depth):
        if i not in d['tape']:return None
        b,s,t=d['tape'][i]
        if b<0 or (min(s,t)<0 and max(s,t)!=0):return -1
        lead+=b-int(s==t==1)
        if lead==0:return i+1
    return 0
def counts(d,t):
    x=np.array([d['tape'][j] for j in range(t)],int).reshape(-1,3)
    return None if (x<0).any() else (int(1+x[:,0].sum()),int(d['k']+x[:,1:].sum()))
def value(d,t,mode='all'):
    f=flag(d,mode)
    if f!=1:return F(int(f<0))
    zh=counts(d,t)
    if zh is None:return F(1)
    return score(t,*zh,mode)
def stats(ds):
    n=len(ds)
    total=sum(d['k'] in [1,2,3] for d in ds)
    print('total',n,'distinct',len({d['pid'] for d in ds}),'mixed',total,'original pass',sum(d['ends'][0]==0 for d in ds))
    for mode in ['thin','all']:
        fs=[flag(d,mode) for d in ds]
        print(mode,'unknown',fs.count(-1),'positive triggers',fs.count(1))
if __name__=='__main__':
    import sys
    ds=records(sys.argv[1],True)
    stats(ds)
