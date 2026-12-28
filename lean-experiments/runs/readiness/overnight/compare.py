"""Matched hard-budget empirical replay simulations. Treat each full draw as a cluster."""
from forecast import *
from collections import Counter
BASE=D.parent/'design2'/'multilevel'
def dynamic(d):
    # Earlier adaptive gate, same law as the thinned screen but different coupling.
    a,s,t,u=d['ends']
    cost=3
    if min(a,s)<0:return -1,cost
    if a!=s and d['coin']:accepted=True
    else:
        cost+=1
        if t<0:return -1,cost
        if a==s==0:accepted=bool(t)
        elif (a==s==1 and not t) or (a!=s and t):accepted=True
        else:
            cost+=1
            if u<0:return -1,cost
            accepted=bool(u) if a!=s else not u
    if not accepted:return 0,cost
    return (d['b'] if d['k']>=0 else -1),cost+2
def info(d):
    f=flag(d,'all')
    h,c=dynamic(d)
    if h==1:assert f==1
    return [c,h,5+2*int(d['k'] in (1,2,3)),f]
def paths(d,coarse):
    costs=np.zeros(33,int)
    clear=np.zeros(33,int)
    y=1;bar=0;unknown=False
    for t in range(32):
        if t>=8 or y>=3 or not coarse:bar=max(bar,y)
        if t not in d['tape']:raise ValueError((d['i'],t))
        b,s,u=d['tape'][t]
        costs[bar]+=3+int(s!=0)
        if b==-1 or (min(s,u)<0 and max(s,u)!=0):
            unknown=bar==0
            break
        y+=b-int(s==u==1)
        if not y:
            clear[bar]=1
            break
    return costs,clear,unknown
def trace(ds,coarse):
    c=np.zeros((len(ds),33),np.int32);a=np.zeros_like(c)
    unk=np.zeros(len(ds),bool)
    for i,d in enumerate(ds):
        if dynamic(d)[0]==1:c[i],a[i],unk[i]=paths(d,coarse)
    return c,a,unk
def schedule(ids,p,base,c,a,indices,B):
    # Complete each lead threshold in index order. Only cleared jobs count.
    h=base.copy()
    done=np.zeros_like(base)
    for lev in range(1,33):
        spend=c[ids,lev]*indices
        rel=a[ids,lev]*indices
        if not np.any(spend):continue
        inc=np.cumsum(spend,axis=1)
        done+=np.sum(rel*(inc+h[:,None]<=2*B),axis=1)
        h+=inc[:,-1]
    return done,np.minimum(2*B,h)
def draw(n,ds,rng,reps):
    x=rng.integers(0,len(ds),size=(reps,n))
    features=np.array([info(d) for d in ds],dtype=np.int16)
    cost=features[x,0].sum(1)
    fullcost=features[x,2].sum(1)
    flag=features[x,1]
    s=(flag!=0).sum(1)
    rows,cols=np.nonzero(flag)
    slots=np.arange(len(rows))-np.repeat(np.cumsum(s)-s,s)
    ids=np.zeros((reps,max(1,s.max())),int)
    ids[rows,slots]=x[rows,cols]
    mask=np.arange(ids.shape[1])[None,:]<s[:,None]
    return x,cost,fullcost,s,ids,mask,features
def simulate(ds,n,B,reps,seed,plans,select=False):
    rng=np.random.default_rng(seed)
    P=read(BASE/'plan4.json')
    if select:assert n==P['n'] and B==P['B']
    c,a,_=trace(ds,False)
    cc,aa,unk=trace(ds,True)
    ssets={name:empirical(ds,t,'all',v) for name,t,v in plans}
    # Same full acquisition, but average the comparison order and pairing.
    avg={}
    for t in [4,8,12,16]:
        def survival(d):
            f=flag(d,'all')
            if f!=1:return float(f<0)
            z=counts(d,t)
            if z is None:return 1.
            return float(ordered_coeff(t,*z)/coeff(t,*z)[1])
        avg[t]=np.array([survival(d) for d in ds])
    weights=(20,9);cut=cutoff(n,*weights)
    j=int(binom.ppf(.05,n,.04))
    ticket=(.05-binom.cdf(j-1,n,.04))/binom.pmf(j,n,.04)
    rate=Counter();work=Counter();overrun=Counter()
    def add(key,passage,cost):
        rate[key]+=np.sum(passage)
        work[key]+=np.sum(np.minimum(cost,2*B))/2
        overrun[key]+=np.sum(cost>2*B)
    def test(count):return (count<j)+ticket*(count==j)
    for b0 in range(0,reps,500):
        r=min(500,reps-b0)
        x,g,gfull,s,ids,valid,features=draw(n,ds,rng,r)
        add('screen',test(s)*(g<=2*B),g)
        done,paid=schedule(ids,None,g,c,a,valid,B)
        add('count32',test(s-done)*(g<=2*B),paid)
        for t in [4,8,12,16]:
            # full triplets at the same charged cost as the new score
            v=np.array([0 if f[3]==0 else int(f[3]<0 or (path(d,t) or 0)<=0) for d,f in zip(ds,features)])
            # When K=1, use the recorded gate coin for the fixed count baseline.
            v*=np.array([int(flag(d,'thin')!=0) for d in ds])
            cost=gfull+4*t*(features[x,3]==1).sum(1)
            add(f'ordered{t}',test(v[x].sum(1))*(cost<=2*B),cost)
            q=avg[t][x]
            ri,rj=np.nonzero(q)
            nr=np.bincount(ri,weights=rng.random(len(ri))<q[ri,rj],minlength=r)
            add(f'averaged{t}',test(nr)*(cost<=2*B),cost)
        for name,t,v in plans:
            cost=gfull+4*t*(features[x,3]==1).sum(1)
            score=ssets[name]
            active=score[x]
            w0,w1=np.nonzero(active)
            y=active[w0,w1]
            rounded=np.floor(2*y+rng.random(len(w0))).astype(int)
            total=np.bincount(w0,weights=np.array([0,9,20])[rounded],minlength=r)
            add(name,(total<=cut)&(cost<=2*B),cost)
        if select:
            upfront=g+(cc[ids,0]*valid).sum(1)
            live=(aa[ids,0]==0)&valid
            k=live.sum(1)
            u=(((features[ids,1]<0)|unk[ids])&live).sum(1)
            coin=rng.random(r);ms=np.zeros(r,int);cs=np.full(r,n+1,int)
            for l,(cnt,amb) in enumerate(zip(k,u)):
                acts=[]
                for val in range(cnt-amb,cnt+1):
                    cumul=0.
                    for _,m,f,w in P['rule'].get(str(val),[]):
                        cumul+=w
                        if coin[l]<cumul:
                            acts.append((m,f));break
                if len(acts)==amb+1:
                    ms[l]=min(a0 for a0,b1 in acts);cs[l]=max(b1 for a0,b1 in acts)
            chosen=(np.cumsum(live,axis=1)<=ms[:,None])&live
            done,paid=schedule(ids,None,upfront,cc,aa,chosen,B)
            add('selective',((done>=cs)&(upfront<=2*B)),paid)
    return [dict(n=n,B=B,method=name,reps=reps,rate=v/reps,charge_if_exhaustive=work[name]/reps,
                 overflow=overrun[name]/reps if name not in ['count32','selective'] else '') for name,v in rate.items()]
def run(tag):
    ds=records(tag)
    params=[(f'{name}{t}',t,v) for name,v in [('closed','algebra'),('fitted','0.18')] for t in [4,8,12,16]]
    grid=[(722,3000),(600,3000),(840,3000),(960,3000),(1200,6000),(1440,6000),(1680,6000),(1920,6000)]
    rows=[]
    for j,(n,B) in enumerate(grid):
        rows.extend(simulate(ds,n,B,10000,917619+j,params,j==0))
        print(n,B,[(r['method'],round(r['rate'],3)) for r in rows if r['n']==n],flush=True)
    save(tag+'-comparison.csv',rows)
if __name__=='__main__':run(sys.argv[1])
