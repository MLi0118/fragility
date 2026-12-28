"""Frozen analysis only. The full planned ledger is required."""
from protocol import *
from calibrate import endpoint,certified
import csv
def records(tag):
    p=verify(tag);n=p['n'];root=D/tag;fp=sha(root/'schedule.json')
    end=read(root/'done.json');assert end['plan']==fp
    pool=population(tag)
    base={};ref={};pairs={};cost=0
    assert len(list(root.glob('raw-*.json')))==len(list(root.glob('lean-*.json')))==end['batches']
    for j in range(end['batches']):
        raw=root/f'raw-{j:04}.json'
        b=read(raw);v=read(root/f'lean-{j:04}.json')
        assert sha(raw)==v['raw'] and b['plan']==fp
        for task,c,y in zip(b['tasks'],b['cases'],v['labels'],strict=True):
            i=c['index'];t=c.get('t',-1)
            assert c['row']==pool[p['indices'][i]]
            for a,d in y.items():
                if not d.get('absorbed'):
                    assert d['first'] and d['second']
                    if d['status']!='unknown':assert d['first']['status']==d['second']['status']==d['status']
                cost+=dict(A=1,B=1,S=.5,T=.5,U=.5,E=.75)[a]
            code={a:verdict(d) for a,d in y.items()}
            if b['stage']=='screen':
                assert set(y)==set('ASTU') and t==-1 and task==i==len(base)
                base[i]=screening(dict(c,outcomes=y))
            elif b['stage']=='reference':
                assert t==0 and i not in ref and task==[i,0] and set(y)==set(requests(*base[i]))
                ref[i]=code
            else:
                assert b['stage']=='replay' and task==[i,t] and set(y)==set('BEST') and (i,t) not in pairs
                pairs[i,t]=code
    assert cost==end['work']<=p['cap'] and len(base)==n
    assert set(ref)=={i for i in base if requests(*base[i])}
    flags=set()
    for i,r in ref.items():
        if eligible(*base[i],r['B'],r.get('E')):flags.add(i)
    assert set(pairs)=={(i,t) for i in flags for t in range(1,9)}
    for i in range(n):
        b=ref.get(i,{}).get('B');e=ref.get(i,{}).get('E')
        yield base[i],b,e,[pairs[i,t] for t in range(1,9)] if i in flags else []
def analyze(tag):
    root=D/tag;p=verify(tag);s=read(D/'freeze.json')[tag]
    tickets=read(root/'tickets.json')
    rows=[]
    for i,((state,b,e,tape),ticket) in enumerate(zip(records(tag),tickets,strict=True)):
        cells=attainable(*state,b,e,tape)
        y=values(cells)
        row=dict(i=i,statement=p['indices'][i],trigger=int(bool(tape)),possibilities=len(cells),
                 unresolved=int(None in state[0] or (requests(*state) and b is None) or
                 ('E' in requests(*state) and e is None) or any(None in r.values() for r in tape)))
        for a in ['mid','wide']:
            row[a]=y[a];row[a+'_price']=price(a,y[a],ticket[a])
        rows.append(row)
    with (D/(tag+'-results.csv')).open('w') as f:
        w=csv.DictWriter(f,rows[0].keys());w.writeheader();w.writerows(rows)
    n=len(rows)
    res=dict(tag=tag,n=n,distinct=len(set(p['indices'])),work=read(root/'done.json')['work'],
             unresolved=sum(z['unresolved'] for z in rows),hits=sum(z['trigger'] for z in rows))
    print(res,flush=True)
    for a,scale in [('wide',1),('mid',2)]:
        cnt=Counter(row[a+'_price'] for row in rows)
        score=sum(k*x for k,x in cnt.items())
        pv=certified(n,score,F(scale,50))
        cut=s[a]['cut'];alpha=denom(tag,a)
        assert (score<=cut)==(alpha*pv<=1)
        res[a]=dict(ones=cnt[20],halves=cnt[9],points=score,cut=cut,passed=score<=cut,p_upper=float(min(1,pv)),alpha=1/alpha,
              proxy_pp=100*sum(row[a] for row in rows)/(scale*n*T[a]['scale']),
              simultaneous_pp=endpoint(n,score,scale,alpha),individual_pp=endpoint(n,score,scale,20))
        print(a,res[a],flush=True)
    save(D/(tag+'-results.json'),res)
if __name__=='__main__':
    assert __debug__
    analyze(sys.argv[1])
