from engine import *
from train import jobs
from scipy.special import bdtr as cdfbin
from math import log

def draw(name,kind,level,seed,size):
    g=ct.CDLL(str(D/'trial.so')).cohort
    p,i=ct.c_void_p,ct.c_int
    g.argtypes=[ct.c_uint64,i,i,p,p,p,i,i,i,i,i,p,p]
    g.restype=None
    vals=[np.ascontiguousarray(v,dtype=np.float64) for v in worlds[name]]
    c=np.empty(size,np.int32);z=np.empty(size)
    g(seed,c.size,len(vals[0]),*[v.ctypes.data for v in vals],kind,*level,c.ctypes.data,z.ctypes.data)
    return c,z
def levels(k,L,r):
    return [(k,L,0,0)]+[(k*2**i,L*4**i,k*2**(i+1),L*4**(i+1)) for i in range(r)]
def price(n,ns,t,rescale,maxk):
    # Tangent upper bound to sup_z F_{p+z}(k)*(1+t*z/m)^m
    p=.02*rescale
    k=np.arange(maxk+1)
    m=sum(ns)
    if not m:return np.log(binom.cdf(k,n,p))
    lo=np.zeros_like(k,dtype=float);hi=lo+1-p
    def score(z):
        r=p+z
        f=cdfbin(k,n,r)
        slope=-(n-k)*binom.pmf(k,n,r)/((1-r)*np.maximum(f,1.e-275))
        return np.where(f<1e-270,-np.inf,slope+t/(1+t*z/m))
    for _ in range(34):
        z=(lo+hi)*.5
        pos=score(z)>0
        lo=np.where(pos,z,lo);hi=np.where(pos,hi,z)
    return np.log(np.maximum(cdfbin(k,n,p+lo),1.e-275))+m*np.log1p(t*hi/m)
def allocate(v,c,B):
    w=np.sqrt(np.maximum(v,1.e-8)/c)
    return np.maximum(1,np.floor(B*w/(w@c))).astype(int)
def search(name,B,kind,seed):
    res=[];scale=2-kind
    ks=([2,3,4,6] if not kind else [1,2,4,8])
    for k in ks:
        for L in ([k*k,4*k*k] if not kind else [1]):
            seed+=10000
            lev=levels(k,L,3)
            samples=[draw(name,kind,l,seed+i,80000) for i,l in enumerate(lev)]
            for r in [1,2,3]:
                pars=lev[:r+1]
                v=np.array([z.var() for c,z in samples[:r+1]])
                c=np.array([s.mean()/2 for s,z in samples[:r+1]])
                for frac in [.88,.96]:
                    ns=allocate(v,c,B*frac)
                    n=ns[0]
                    if n<10:continue
                    # Independent training sampling. A common upper price table for each tilt.
                    costs=0;zz=[]
                    for i,(s,m) in enumerate(zip(pars,ns)):
                        cash,z=draw(name,kind,s,seed+10+101*r+5*int(100*frac)+i,(800,m))
                        costs=costs+cash.sum(1)
                        zz.append(z)
                    base=zz[0].sum(1).astype(int)
                    for frac_t in [.28,.48,.68,.88]:
                        t=max(1,int(n*frac_t))
                        bound=price(n,ns[1:],t,scale,max(base))[base]
                        evidence=sum(np.log1p(t*z/m).sum(1) for z,m in zip(zz[1:],ns[1:]))
                        val=np.mean((costs<=2*B)&(bound+log(20)<evidence))
                        res.append(dict(world=name,B=B,kind=kind,levels=pars,ns=ns.tolist(),tilt=t,train=val))
    return max(res,key=lambda r:r['train'])
def validate(rule,seed,reps=12000):
    name,B,kind,lev,ns,t=[rule[x] for x in ['world','B','kind','levels','ns','tilt']]
    # A separate rational upper check of the p-value table is made by exact.py.
    limit=min(ns[0],int(.13*ns[0]+55))
    bound=price(ns[0],ns[1:],t,2-kind,limit)
    ok=0;skip=0;unc=0;ave=[]
    for start in range(0,reps,1000):
        costs=0;evidence=0
        for i,(s,m) in enumerate(zip(lev,ns)):
            cash,z=draw(name,kind,s,seed+start+i,(1000,m))
            costs=costs+cash.sum(1)
            if i:evidence+=np.log1p(t*z/m).sum(1)
            else:base=z.sum(1).astype(int)
        passed=(base<=limit)&(bound[base.clip(max=limit)]+log(20)+1e-6<evidence)
        ok+=np.sum(passed&(costs<=2*B));skip+=np.sum(costs>2*B);unc+=passed.sum();ave.append(costs.mean()/2)
    return dict(rule,pass_rate=ok/reps,overflow=skip/reps,uncapped=unc/reps,mean=np.mean(ave),reps=reps)
if __name__=='__main__':
    worker=int(sys.argv[1])
    for i,(name,B) in enumerate(jobs):
        if i%3!=worker:continue
        rows=[]
        for kind in (0,1):
            plan=search(name,B,kind,900001+kind*1000000+55000*i)
            r=validate(plan,2701800+kind*500000+i*20000)
            rows.append(r)
            print(i,name,kind,r['pass_rate'],r['overflow'],r['ns'],flush=True)
        (D/f'signed{i}.json').write_text(json.dumps(rows,indent=1))
