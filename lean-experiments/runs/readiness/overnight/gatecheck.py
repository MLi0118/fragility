"""Sensitivity to rare coin outcomes. Integrate all 48 role/coin assignments for adaptive counting."""
from paired import *
def run(tag,ds):
    # Every possible screen assignment can be evaluated for resolved screens.
    # Force each unresolved screen to cost the full 3.5 and count against passage.
    feat=[]
    c=np.zeros((len(ds),33),int);a=c.copy()
    q=[]
    for i,d in enumerate(ds):
        if flag(d,'all')==1:
            c[i],a[i],_=paths(d,False)
        z=[]
        for vec in itertools.permutations(d['ends']):
            for coin in (0,1):
                h,price=dynamic(dict(d,coin=coin,ends=vec)) if d['k']>=0 else (-1,7)
                z.append([int(bool(h)),price])
                assert h!=1 or flag(d,'all')==1
        feat.append(z)
        q.append(np.mean(z,0)[0]*(1-a[i].sum()))
    feat=np.array(feat,np.int16)
    q=np.array(q)
    print(tag,'averaged survival 32',q.mean())
    u=empirical(ds,8,'all','0.18')
    v=np.column_stack([q,probs(u)])
    mat=v[v.sum(1)>0]
    rng=np.random.default_rng(22222)
    mass=np.ones(len(mat)+1)/len(ds)
    mass[-1]=1-mass[:-1].sum()
    boot=rng.multinomial(len(ds),mass,size=6000)[:,:-1]@mat/len(ds)
    n=722
    delta=powerbatch(n,cutoff(n,20,9),boot[:,1],boot[:,2])-binary(n,boot[:,0])
    print('722 no cap',binary(n,q.mean()),'new minus counting central 95%',np.quantile(delta,[.025,.975]))
    out=[]
    for n,B in [(600,3000),(722,3000),(840,3000),(960,3000),(1680,6000)]:
        rate=0;total=0;miss=0
        for _ in range(40):
            x=rng.integers(len(ds),size=(500,n));z=feat[x,rng.integers(48,size=x.shape)]
            g=z[:,:,1].sum(1)
            f=z[:,:,0]
            s=f.sum(1)
            r,j=f.nonzero()
            ids=np.zeros((500,s.max()),int)
            ids[r,np.arange(len(r))-np.repeat(np.cumsum(s)-s,s)]=x[r,j]
            mask=np.arange(s.max())[None,:]<s[:,None]
            done,paid=schedule(ids,None,g,c,a,mask,B)
            k,t=boundary(n)
            rate+=np.sum(((s-done<k)+t*(s-done==k))*(g<=2*B))
            total+=paid.sum()/2
            miss+=np.sum(done<(a.sum(1)[ids]*mask).sum(1))
        print(n,rate/20000,total/20000,miss/20000)
        out.append(dict(tag=tag,n=n,B=B,count32=rate/20000,avg_charge=total/20000,missed_clearance=miss/20000))
    return out
if __name__=='__main__':save('gatecheck.csv',sum([run(tag,records(tag)) for tag in ('dev','test')],[]))
