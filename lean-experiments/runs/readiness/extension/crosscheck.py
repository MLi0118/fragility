"""Rebuild the conservative price audit directly from raw observations and clean checks."""
import sys,json,hashlib
from pathlib import Path
from fractions import Fraction as F
from math import comb
from collections import Counter,defaultdict
P=Path(__file__).resolve().parent
sys.path.append(str(P.parent/'overnight'))
from interval import check
def read(p):return json.loads(p.read_text())
def audit(tag):
    old=tag=='prior'
    d=P.parent/'overnight/test' if old else P/tag
    tickets=read(d/'tickets.json')
    prices=read(P.parent/'overnight/table-8-all-0.18.json')['values']
    fresh={}
    for line in (P/'fresh'/(tag+'.jsonl')).open():
        r=json.loads(line);v=r['out']
        assert v['first']['status']==v['second']['status']==v['status']
        fresh[r['key']]=v['status']
    used=set()
    rows=defaultdict(dict);bad=[set(),set()];term=set();warnings=Counter()
    for raw in sorted(d.glob('raw-*.json')):
        b=read(raw)
        if old and b['stage'] not in ('screen','ref','first'):continue
        for c,vs in zip(b['cases'],read(raw.with_name(raw.name.replace('raw','lean')))['labels'],strict=True):
            i=c['index'];t=c.get('t',-1)
            if t<0 and len(c['streams']['A'])<2:term.add(i)
            for a,rec in vs.items():
                seq=c['fourth']['ends']['S'] if a=='U' else c['ends'][a]
                ident=hashlib.sha256(json.dumps([c['row']['statement'],seq]).encode()).hexdigest()
                u=fresh[ident];used.add(ident)
                s=rec['status']
                if 'unknown' in [s,u] or (s=='solved')!=(u=='solved'):
                    bad[1].add(i)
                    if b['stage'] in ('screen','ref','first'):bad[0].add(i)
                rows[i][t,a]=int(s!='solved')
    assert used==set(fresh) and len(rows)==len(tickets)==1680
    for j,name in enumerate(['mid'] if old else ['mid','wide']):
        target=read(P/'fresh'/(tag+'.json'))[name]
        cost=0;power=1 if j else 2;den=20 if old else 80
        for i,data in rows.items():
            if i in bad[j]:cost+=20;continue
            m=sum(data[-1,x] for x in 'ASTU')
            if not m or (m==4 and (not j or i in term or data[0,'E'])) or not data[999,'B']:continue
            k=1+sum(data[t,'B'] for t in range(8));h=m+sum(data[t,x] for t in range(8) for x in 'ST')
            if j:
                l=sum(data[t,'E'] for t in range(9))
                allstrings=comb(9,k)*comb(20,h)*comb(9,l)
                # count strings with an eligible trigger
                gate=comb(8,k-1)*((comb(20,h)-comb(16,h))*comb(9,l)-(comb(16,h-4) if h>=4 else 0)*(comb(8,l-1) if l else 0))
                base=comb(8,k-1)*comb(19,h-1)*comb(9,l)
                sub=min((comb(9,k)*comb(17,h-3)*comb(9,l) if h>=3 else 0),
                        (comb(9,k)*comb(19,h-1)*comb(8,l-1) if l else 0))
                y=F(max(0,base-sub),gate)
            else:y=F(prices[21*k+h],10**7)
            ticket=tickets[i]*100 if old else tickets[i][j]
            z=(2*y.numerator*10**9+y.denominator*(999999999-ticket))//(10**9*y.denominator)
            cost+=[0,9,20][z]
        assert cost==target['envelope']['points'] and len(bad[j])==target['affected']
        p=F(str(target['envelope']['upper_pp']))*power/100
        a,b,w=check(1680,20,9,cost,p.numerator,p.denominator)
        assert a*den<=b
        x,y,w=check(1680,20,9,cost,power,50)
        assert abs(x/y-target['envelope']['p_value'])<1e-12
        print(tag,name,'bad',len(bad[j]),'price',cost,'p',x/y,'upper pp',float(p*100/power),'tail at upper',a/b,flush=True)
for name in ['external','goedel','prior']:audit(name)
