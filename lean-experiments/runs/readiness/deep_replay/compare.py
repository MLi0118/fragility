"""Sensitivity of replay counts to 100k rescoring of resource failures, with primary data unchanged."""
from analyze import *
def compare(m):
    n,prior,cases=load(m)
    lookup={}
    for s in (D/f'{m}-limits.jsonl').read_text().splitlines():
        z=json.loads(s)
        lookup[z['problem'],tuple(z['ids'])]=z['check']['status']
    kinds=Counter()
    impact=Counter()
    rows=[]
    for i,ls in cases.items():
        y=[]
        y2=[]
        for c in ls:
            raw=triple(c)
            new=raw.copy()
            for k,a in enumerate('BST'):
                v=c['outcomes'][a]
                if v['status']!='resource_failure':continue
                pid=prior[i]['row']['problem_id']
                alt=lookup[pid,tuple(c['ends'][a])]
                kinds[alt]+=1
                new[k]=flag(alt)
                impact[(a,alt)]+=int(c['t']<16)
                msg=[t['data'] for t in v['first']['verification']['messages'] if t['severity']=='error']
                assert any('maximum number of heartbeats' in t or 'maximum recursion depth' in t or 'deterministic timeout' in t for t in msg)
            y.append(raw);y2.append(new)
        t=walk(y[:16]);t2=walk(y2[:16])
        a=np.array(y[:16]);b=np.array(y2[:16])
        up1=survival(16,int(a[:,0].sum()),int(a[:,1:].sum())) if a.min()>=0 else 1
        up2=survival(16,int(b[:,0].sum()),int(b[:,1:].sum())) if b.min()>=0 else 1
        rows.append(dict(index=i,step50=t[0],step100=t2[0],unknown50=t[1],unknown100=t2[1],
             fresh50=int((a[:,0]==0).sum()),fresh100=int((b[:,0]==0).sum()),
             ending50=int((a[:,1:]==0).sum()),ending100=int((b[:,1:]==0).sum()),
             both_fail=int((a[:,1:]==1).all(axis=1).sum()),avg50=up1,avg100=up2))
    save(D/f'{m}-limit-impact.csv',rows)
    print(m,len(lookup),'unique',Counter(lookup.values()),'total',kinds,'first 16',impact)
    for key in ('50','100'):
        totals={k:sum(r[k+key] for r in rows) for k in ('fresh','ending','avg')}
        clears=sum(r['step'+key] is not None for r in rows)
        print(key,clears,totals,'mean clearance',1-totals['avg']/len(rows))
    print('fresh vs pair',sum(r['fresh50'] for r in rows),sum(16-r['both_fail'] for r in rows))
if __name__=='__main__':
    for m in sys.argv[1:]:compare(m)
