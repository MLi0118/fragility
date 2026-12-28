"""Stand-alone checks. No imports from the previous research code."""
import json,csv,hashlib,random
from pathlib import Path
from fractions import Fraction as F
from math import comb
from collections import Counter
from itertools import product
D=Path(__file__).resolve().parent
O=D.parent/'overnight'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def C(a,b):return comb(a,b) if a>=b>=0 else 0
def key(*a):return int(hashlib.sha256(json.dumps(list(a)).encode()).hexdigest()[:32],16)
tab=read(O/'table-8-all-0.18.json')
def check_table():
    # Elevate by a single degree repeatedly, in contrast to matrix multiplication.
    assert (tab['t'],tab['mode'],tab['scale'],tab['r'])==(8,'all',10**7,4)
    a={}
    for k,h in product(range(10),range(21)):
        flag=F(k,9)*sum(F(C(4,j)*C(16,h-j),C(20,h)) for j in (1,2,3))
        u=tab['values'][21*k+h]
        assert type(u)==int and 0<=u<=10**7
        a[k,h]=flag*F(u,10**7)-2*(F(k*h,180)-F(h*(h-1)*(h-2),6840))
    print('base violations',sum(x<0 for x in a.values()))
    m,M=9,20
    while (m,M)!=(36,80):
        if m<36:
            m+=1
            a={(k,h):(k*a.get((k-1,h),0)+(m-k)*a.get((k,h),0))/m for k in range(m+1) for h in range(M+1)}
        else:
            M+=1
            a={(k,h):(h*a.get((k,h-1),0)+(M-h)*a.get((k,h),0))/M for k in range(m+1) for h in range(M+1)}
    assert all(isinstance(x,F) and x>=0 for x in a.values())
    print('final constraints',len(a),'tight',sum(x==0 for x in a.values()),'minimum positive slack',float(min(v for v in a.values() if v)))
def walk(t):
    # Enumerate ordered histories by DP, absorb on first clearance. Counts include the unused fourth.
    a=Counter()
    for j in (1,2,3):a[1,j,1]=C(4,j)*(1 if j==1 else 2)
    for _ in range(t):
        b=Counter()
        for (k,h,r),w in a.items():
            for f,l in product(range(2),range(3)):
                lead=r+f-(l==2)
                if lead:b[k+f,h+l,lead]+=w*C(2,l)
        a=b
    w=Counter()
    for (k,h,r),v in a.items():w[k,h]+=v
    strict=0
    m,M=t+1,2*t+4
    for k,h in product(range(m+1),range(M+1)):
        y=max(0,2*(F(k*h,m*M)-F(C(h,3),C(M,3))))
        surv=F(w[k,h],2*C(m,k)*C(M,h))
        gate=F(k,m)*(1-F(C(h,4)+C(M-h,4),C(M,4)))
        assert 0<=y<=surv<=gate<=1
        strict+=y<surv
    print('depth',t,'strict cells',strict)
def bound(n,price,p,q):
    # Direct binomial masses per conditioning count with one shared denominator q^n.
    # Update by successive probability ratios, never divide a truncated generating function.
    def row(n,p,r):
        v=(q-p)**n
        yield v
        for j in range(min(n,r)):
            v,rem=divmod(v*(n-j)*p,(q-p)*(j+1))
            assert rem==0
            yield v
    best=-1
    for j in range(n+1):
        s=0;prefix=[]
        for v in row(n-j,p,price//20):
            s+=v;prefix.append(s)
        z=sum(v*prefix[min(n-j,(price-9*i)//20)] for i,v in enumerate(row(j,2*p,price//9)))
        if z>best:best=z;arg=j
    return F(best,q**n),arg
def check_record():
    f=read(O/'freeze.json')
    assert sha(O/'freeze.json')=='c790a95458bbaacca36a885f0bf87b243de32029c05c9ef4ee821d00be2b8280'
    assert all(sha(O/p)==v for p,v in f['sha256'].items())
    R=O/'test';s=read(R/'schedule.json');n=s['n']
    pop=read(O.parent/'population.json')
    tickets=read(R/'tickets.json')
    assert n==1680 and len(tickets)==n
    ledger={}
    for raw in sorted(R.glob('raw-*.json')):
        b=read(raw);v=read(raw.with_name(raw.name.replace('raw','lean')))
        assert b['plan']==sha(R/'schedule.json') and v['raw']==sha(raw)
        if b['stage'] not in ('screen','ref','first'):continue
        for c,labels in zip(b['cases'],v['labels'],strict=True):
            i=c['index'];t=c.get('t',-1)
            assert c['row']==pop[random.Random(key(s['master'],'draw',i)).randrange(len(pop))]
            assert (i,t) not in ledger
            ledger[i,t]={a:None if x['status']=='unknown' else int(x['status']!='solved') for a,x in labels.items()}
    stat=Counter();work=2.5*n;worst=0
    for i in range(n):
        y=ledger.pop((i,-1));h=list(y.values());u=0
        assert set(y)==set('ASTU')
        if None in h:u=10**7
        elif 0<sum(h)<4:
            work+=1
            ref=ledger.pop((i,999))['B']
            if ref is None:u=10**7
            elif ref:
                work+=16
                q=[ref]
                for t in range(8):
                    row=ledger.pop((i,t))
                    q.append(row['B']);h.extend([row['S'],row['T']])
                u=10**7 if None in h+q else tab['values'][21*sum(q)+sum(h)]
        base,r=divmod(2*u,10**7)
        stat[base+(tickets[i]<r)]+=1
        worst+=[0,9,20][base+(r>0)]
    assert not ledger
    score=20*stat[2]+9*stat[1]
    print(stat,work,score,worst)
    assert (score,work,worst)==(748,5446,836)
    for c,p,q,ok in [(score,1,25,True),(1043,1,25,True),(1044,1,25,False),(score,37,1250,True),(score,147,5000,False)]:
        v,j=bound(n,c,p,q)
        assert (v<=F(1,20))==ok
        print('price',c,'mean',p/q,'p bound',float(v),'arg',j)
if __name__=='__main__':
    check_table()
    for t in [0,1,2,3,4,8,12,16,32,64]:walk(t)
    check_record()
