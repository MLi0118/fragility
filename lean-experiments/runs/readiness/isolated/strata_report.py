from strata import *
import csv
from collections import defaultdict
from calibrate import endpoint
from scipy.optimize import brentq
import numpy as np
def C(n,k):return comb(int(n),int(k)) if 0<=k<=n else 0
@lru_cache(None)
def tab(t):return T['wide'] if t==8 else read(D/'depth16.json')
def y(t,k,h,l):return tab(t)['scores'][(k*(2*t+5)+h)*(t+2)+l]
@lru_cache(None)
def signed(t,k,h,l,gap=0):
    m=t+1;M=2*t+4
    num=0
    for f,r,e in itertools.product(range(2),range(3),range(2)):
        weight=C(t,k-f)*C(2,r)*C(M-3,h-1-r)*C(t,l-e)
        if not weight:continue
        pred=[F(C(h-1-r,2),C(M-3,2)),F(l-e,t)]
        if F(k-f,t)-min(pred)>F(gap,8):
            num+=weight*(f-(e if pred[1]<pred[0] else int(r==2)))
    gate=C(t,k-1)*((C(M,h)-C(M-4,h))*C(m,l)-C(M-4,h-4)*C(t,l-1))
    assert gate or num==0
    return F(num,gate or 1)
def check():
    for t in [8,16]:
        m=t+1;M=2*t+4;s=tab(t)['scale'];d,J,L=tab(t)['degree']
        assert d==L and M==J and s==10**8
        z=np.array(tab(t)['scores'],object).reshape(m+1,M+1,m+1)
        assert all(type(v)==int and 0<=v<=s for v in z.flat)
        lift=np.array([[C(d-m,K-k) for k in range(m+1)] for K in range(d+1)],object)
        tight=0
        for h in range(M+1):
            a=np.empty((m+1,m+1),object);b=a.copy();e=a.copy()
            for k,l in np.ndindex(a.shape):
                a[k,l]=C(t,k-1)*((C(M,h)-C(M-4,h))*C(m,l)-C(M-4,h-4)*C(t,l-1))*z[k,h,l]
                p=C(t,k-1)*C(M-1,h-1)*C(m,l)
                b[k,l]=s*(p-C(m,k)*C(M-3,h-3)*C(m,l))
                e[k,l]=s*(p-C(m,k)*C(M-1,h-1)*C(t,l-1))
            delta=np.minimum(lift@(a-b)@lift.T,lift@(a-e)@lift.T)
            assert delta.min()>=0
            tight+=int((delta==0).sum())
        print(t,'constraints',(M+1)*(d+1)**2,tight,flush=True)
    print(downsides(),flush=True)
@lru_cache(None)
def downsides():
    return [-min(signed(16,int(k),int(h),int(l),j) for k,h,l in np.ndindex(18,37,18)) for j in range(3)]
def rows():
    p=verified(TAG);end=read(R/'done.json');pool=population('dm')
    assert end['plan']==sha(R/'schedule.json')
    base=[];gates=defaultdict(dict);tapes=defaultdict(dict);cost=0
    for i in range(end['batches']):
        path=R/f'raw-{i:04}.json';raw=read(path);labels=read(R/f'lean-{i:04}.json')
        assert labels['raw']==sha(path) and raw['plan']==end['plan']
        for c,v in zip(raw['cases'],labels['labels'],strict=True):
            j=c['index'];assert c['row']==pool[p['indices'][j]]
            for a,w in v.items():
                cost+=dict(A=1,S=.5,T=.5,U=.5,B=1,E=.75)[a]
                if not w.get('absorbed'):
                    assert w['first'] and w['second']
                    if w['status']!='unknown':assert w['status']==w['first']['status']==w['second']['status']
            if raw['stage']=='screen':
                assert j==len(base) and set(v)==set('ASTU')
                base.append(screening(dict(c,outcomes=v)))
            elif raw['stage'] in ['gate','complete']:
                a=c['route']
                assert len(a)==1 and a not in gates[j] and c['t']==0
                gates[j][a]=verdict(v[a])
            else:
                assert raw['stage']=='replay' and set(v)==set('BEST') and c['t'] not in tapes[j]
                tapes[j][c['t']]={a:verdict(w) for a,w in v.items()}
    assert len(base)==N and cost==end['work']<=p['cap']
    for i,state in enumerate(base):
        a=route(state);g=gates[i]
        assert ''.join(g)==(a+next_arm(state,a,g[a]) if a else '')
        b,e=g.get('B'),g.get('E');flag=eligible(*state,b,e)
        assert not flag or len(g)==2
        assert sorted(tapes[i])==(list(range(1,17)) if flag else [])
        yield state,g,[tapes[i][t] for t in range(1,17)] if flag else []
def feasible(state,g,tape,t):
    if not tape:return []
    s,l,m=state
    e=g['E'];tape=tape[:t]
    return [(k+1,h+j,r) for j in (rangeof(s) if m else [4]) if j and (j<4 or e!=1)
            for k in rangeof([v['B'] for v in tape])
            for h in (rangeof([v[a] for v in tape for a in 'ST']) if m else [2*t])
            for r in rangeof([v['E'] for v in tape]+[e if j<4 else 0])]
def measure(state,g,tape,t):
    cells=feasible(state,g,tape,t)
    sure=tape and g['B']==1 and 1 in state[0] and (0 in state[0] or g['E']==0)
    upper=max((y(t,*c) for c in cells),default=0)
    low=[min([signed(t,*c,j) for c in cells]+([] if sure else [F(0)])) for j in range(3)]
    return upper,low
def lower(cs):
    def value(i,exact):
        # Translate an unstratified threshold to the sampled part.
        u=F(i*242,240*10000)
        ans=0
        for c,d in zip(downsides(),cs):
            for r in [F(1,4),F(1,2),F(9,10)]:
                if exact:ans+=math.prod(((c+(1-r)*u+r*v)/(c+u))**n for v,n in d.items())
                else:ans+=math.exp(sum(n*math.log(float((c+(1-r)*u+r*v)/(c+u))) for v,n in d.items()))
        return ans/9
    lo=-1;hi=10000
    while hi>lo+1:
        i=(lo+hi)//2
        if value(i,False)>=80:lo=i
        else:hi=i
    if lo>=0:assert value(lo,True)>=80
    assert value(hi,True)<80
    return dict(capital=float(value(0,False)),positive=lo>=0,lower_pp=max(0,lo)/100)
def upper(points,den):
    def mean(i):return (F(242*i,10000)-2*cap)/240
    u=brentq(lambda p:numeric(N,points,p)-1/den,1e-10,.5)
    i=math.ceil(1e4*(240*u+2*float(cap))/242)
    assert certified(N,points,mean(i))*den<=1<certified(N,points,mean(i-1),False)*den
    return i/100
def run():
    tickets=read(R/'tickets.json');meta=read(D/'strata-lock.json')
    ledger=[];cs=[Counter() for _ in range(3)]
    for i,((state,g,tape),tick) in enumerate(zip(rows(),tickets,strict=True)):
        z=dict(i=i,hit=int(bool(tape)),unresolved=int(None in state[0] or None in g.values() or any(None in v.values() for v in tape)))
        for t in [8,16]:
            u,w=measure(state,g,tape,t)
            z['y'+str(t)]=u;z['p'+str(t)]=price('wide',u,tick)
            z['l'+str(t)]=float(w[0])
            if t==16:
                for a,c in zip(w,cs):c[a]+=1
        ledger.append(z)
    with (D/'sd-results.csv').open('w') as f:
        w=csv.DictWriter(f,ledger[0].keys());w.writeheader();w.writerows(ledger)
    hits=sum(z['hit'] for z in ledger)
    result=dict(n=N,hits=hits,unresolved=sum(z['unresolved'] for z in ledger),work=read(R/'done.json')['work'],lower=lower(cs))
    print(result,flush=True)
    for t,den in [(8,80),(16,40)]:
        points=sum(z['p'+str(t)] for z in ledger);cut=meta['cuts'][str(t)]
        pv=certified(N,points,p0);assert (points<=cut)==(den*pv<=1)
        d=dict(points=points,cut=cut,passed=points<=cut,p_upper=float(pv),upper_pp=upper(points,den),
               proxy_pp=(240*sum(z['y'+str(t)] for z in ledger)/(10**8*N)+float(2*cap))*100/242,
               lower_proxy_pp=240*100*sum(z['l'+str(t)] for z in ledger)/(242*N),cost=result['work']-(16-t)*2.75*hits)
        print(t,d,flush=True);result[str(t)]=d
    save(D/'sd-results.json',result)
if __name__=='__main__':run()
