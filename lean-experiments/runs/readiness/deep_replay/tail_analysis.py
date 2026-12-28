from analyze import *
from fractions import Fraction
def keys():
    seen=set()
    for m in ['goedel','deepseek']:
        root=D.parent/'confirmation'/m
        files=list(root.glob('group-*.json'))+list((D/m).glob('block-*.json'))+list((D/m/'replication').glob('block-*.json'))
        for f in files:
            for c in read(f)['cases']:
                for chain in c['streams'].values():
                    for z in chain:
                        assert z['seed'] not in seen
                        seen.add(z['seed'])
    assert len(seen)==8557
    return seen
def run(m,seen):
    n,prior,cases=load(m)
    root=D/m/'tail'
    plan=read(root/'plan.json')
    assert hashlib.sha256((root/'plan.json').read_bytes()).hexdigest()==read(root/'done.json')['plan']
    counts=Counter()
    charge=0;seconds=0;tokens=0
    for j,block in enumerate(plan['blocks']):
        path=root/f'block-{j}.json'
        raw=read(path)
        label=read(root/f'verdicts-{j}.json')
        assert label['sha']==hashlib.sha256(path.read_bytes()).hexdigest()
        for z in raw['timings']:
            seconds+=z['prefill_seconds']+z['decode_seconds']
            tokens+=z['generated']
        for c,(i,t),v in zip(raw['cases'],block,label['out'],strict=True):
            assert (i,t)==(c['index'],c['t']) and 16<=t<32
            assert prior[i]['ends']['A'][:128]==c['ends']['A']
            assert len(cases[i])>=16 and walk([triple(a) for a in cases[i][:16]])==(None,None)
            for a in 'BST':
                for z in c['streams'][a]:
                    assert z['seed'] not in seen
                    seen.add(z['seed'])
                counts[v[a]['status']]+=1
                if v[a]['status']=='solved':
                    assert v[a]['second']['status']=='solved'
                    assert v[a]['first']['verification']['audit']==v[a]['second']['verification']['audit']
            cases[i].append(dict(c,outcomes=v))
            charge+=2
    assert charge==224
    rows=[]
    for i,cs in cases.items():
        cs.sort(key=lambda c:c['t'])
        assert [c['t'] for c in cs]==list(range(len(cs)))
        seq=[triple(c) for c in cs[:32]]
        h,u=walk(seq)
        assert h or len(seq)==32
        plain=np.cumsum([step(r) if step(r)!=None else 0 for r in seq])+1
        if u is None:assert h==next((j for j,b in enumerate(plain,1) if b==0),None)
        rows.append(dict(index=i,steps_observed=len(seq),first_clear=h,uncertain=u,
                  lead_if_active_16=None if (h or u or 99)<=16 else plain[15],
                  lead_if_active_32=None if h or u else plain[-1],
                  path=''.join({1:'+',0:'.',-1:'-',None:'?'}[step(r)] for r in seq)))
    print(m,counts,'charge',charge,'tokens',tokens,'GPU',round(seconds,1))
    for t in [16,20,24,28,32]:
        k=sum((r['first_clear'] or 99)<=t for r in rows)
        unc=sum((r['uncertain'] or 99)<=t for r in rows)
        print(t,k,unc,len(rows),cp(k,len(rows)),(17-k)/(n*1.5))
    save(D/f'{m}-through32.csv',rows)
if __name__=='__main__':
    seen=keys()
    for m in sys.argv[1:]:run(m,seen)
    print('unique stream count including previous studies',len(seen))
