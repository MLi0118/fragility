"""Primary, simultaneous and nominal bounds. Read only complete ledgers."""
from scores import *
from independent import key,sha,read,bound
from collections import Counter,defaultdict
import csv,random
def expect(ledger,st,tasks):
    assert set(ledger[st])==set(tasks),(st,len(ledger[st]),len(tasks))
def measure(tag):
    folder=D/tag
    spec=read(D/'freeze.json')
    assert [sha(folder/f) for f in ('schedule.json','tickets.json')]==spec[tag]
    assert all(sha(D/f)==v for f,v in spec['files'].items())
    sched=read(folder/'schedule.json');s=read(folder/'done.json')
    N=spec['n'];assert N==sched['n']
    assert s['plan']==sha(folder/'schedule.json')
    pool=read(D.parent/'population.json' if tag=='goedel' else D/'external.json')
    ledger=defaultdict(dict);prefix={};streams=set();cost=0
    tickets=read(folder/'tickets.json');assert len(tickets)==N
    for j in range(s['batches']):
        raw=folder/f'raw-{j:04}.json';b=read(raw);v=read(folder/f'lean-{j:04}.json')
        assert sha(raw)==v['raw'] and b['plan']==s['plan']
        st=b['stage']
        for c,y in zip(b['cases'],v['labels'],strict=True):
            i=c['index'];idx=random.Random(key(sched['master'],'draw',i)).randrange(len(pool))
            assert c['row']==pool[idx] and sched['indices'][i]==idx
            z=(i,c.get('t',-1))
            assert z not in ledger[st]
            if st=='screen':
                assert set(y)==set('ASTU')
                prefix[i]=c['ends']['A'][:128],len(c['streams']['A'])==1
            else:
                assert c['ends']['A']==prefix[i][0]
                assert set(y)==set('B' if st in ('ref','lateRef') else 'BST' if st in ('first','lateBST') else 'E')
            for a in y:
                u,l=(c['fourth'],'S') if a=='U' else (c,a)
                for seg in u['streams'][l]:
                    assert seg['seed'] not in streams
                    streams.add(seg['seed'])
                cost+=dict(A=1,B=1,E=.75,S=.5,T=.5,U=.5)[a]
            ledger[st][z]={a:None if v['status']=='unknown' else int(v['status']!='solved') for a,v in y.items()}
    assert cost==s['work']<=spec['charges'][1]
    expect(ledger,'screen',[(i,-1) for i in range(N)])
    def count(row):return -1 if None in row.values() else sum(row.values())
    J=[count(ledger['screen'][i,-1]) for i in range(N)]
    mix={i for i,h in enumerate(J) if 0<h<4}
    four={i for i,h in enumerate(J) if h==4 and not prefix[i][1]}
    expect(ledger,'ref',[(i,999) for i in mix])
    expect(ledger,'early',[(i,0) for i in four])
    later={i for i in four if ledger['early'][i,0]['E']==0}
    expect(ledger,'lateRef',[(i,999) for i in later])
    B={i:y['B'] for st in ('ref','lateRef') for (i,_),y in ledger[st].items()}
    first={i for i in mix if B[i]==1}
    other={i for i in later if B[i]==1}
    for st,ids,ts in [('first',first,range(8)),('earlyfirst',first,range(9)),('lateBST',other,range(8)),('lateE',other,range(1,9))]:
        expect(ledger,st,[(i,j) for i in ids for j in ts])
    basecost=2.5*N+len(mix)+16*len(first)
    assert basecost==read(folder/'mid.json')['work']<=spec['charges'][0]
    rows=[]
    for i,h in enumerate(J):
        mid=F(0);wide=F(0);k=l=r=None
        if h<0 or (i in mix and B[i]==None):mid=wide=None
        elif (i in four and ledger['early'][i,0]['E']==None) or (i in later and B[i]==None):wide=None
        elif i in first|other:
            a=[ledger['first' if i in first else 'lateBST'][i,t] for t in range(8)]
            e=[ledger['earlyfirst' if i in first else ('lateE' if t else 'early')][i,t]['E'] for t in range(9)]
            if any(None in v.values() for v in a):
                wide=None
                if i in first:mid=None
            else:
                k=1+sum(v['B'] for v in a);r=h+sum(v['S']+v['T'] for v in a)
                if i in first:mid=binary(k,r)
                if None in e:wide=None
                else:l=sum(e);wide=multi(k,r,l)
        row=dict(index=i,pid=pool[sched['indices'][i]]['problem_id'],J=h,K=k,H=r,L=l)
        for choice,v,ticket in zip(['mid','wide'],[mid,wide],tickets[i],strict=True):
            x=F(1) if v is None else v
            row.update({choice:float(x),choice+'_unc':int(v is None),choice+'_price':rounded(x,ticket)})
        rows.append(row)
    with (D/(tag+'-scores.csv')).open('w') as out:
        w=csv.DictWriter(out,rows[0].keys());w.writeheader();w.writerows(rows)
    result=dict(tag=tag,n=N,distinct=len(set(sched['indices'])),streams=len(streams),mix=len(mix),hits=len(first),
                extra=len(other),early_requests=len(four),early_pass=len(later),mid_cost=basecost,total_cost=cost)
    print(result,flush=True)
    for j,(c,a) in enumerate([('mid',2),('wide',1)]):
        counts=Counter(v[c+'_price'] for v in rows)
        value=sum(k*w for k,w in counts.items())
        p=bound(N,value,a,50)[0]
        for den in (20,80):assert (value<=spec['critical'][str(den)][j])==(p*den<=1)
        z=dict(ones=counts[20],halves=counts[9],unknown=sum(v[c+'_unc'] for v in rows),points=value,
               proxy_pp=100*sum(v[c] for v in rows)/N/a,p_upper=float(p),upper95_pp=upper(N,value,a),
               simultaneous_pp=upper(N,value,a,80),passes_2pp=p*80<=1)
        print(c,z,flush=True)
        result[c]=z
    (D/(tag+'-result.json')).write_text(json.dumps(result,indent=2))
if __name__=='__main__':measure(sys.argv[1])
