"""Independent forward check using conditional gate histograms, vectorized scan, explicit action coin."""
from engine import *
from itertools import product
def hist(name):
    # Four potential endings assigned even if the branch would stop sooner.
    v={}
    for weight,x,q in zip(*worlds[name]):
        for bits in product((0,1),repeat=4):
            f,s,h,t=bits
            w=weight*x**sum(bits)*(1-x)**(4-sum(bits))/2
            for coin in range(2):
                k=3
                if f+s==0:ask=h
                elif f+s==2:
                    k+=h;ask=1-h*t
                elif coin:k=2;ask=1
                else:k+=1-h;ask=h or t
                for flag in [0,1]:
                    key=(k+1+2*ask,flag,x if flag else 0,q if flag else 0)
                    v[key]=v.get(key,0)+w*(q*ask if flag else 1-q*ask)
    order=sorted(v,key=lambda a:-a[1])
    p=np.array([v[k] for k in order])
    assert abs(sum(p)-1)<1e-10
    return np.array(order),p/p.sum()
def check(d,seed,reps=5000):
    n,K,L,B=[d[k] for k in ['n','K','L','B']]
    rng=np.random.default_rng(seed)
    keys,p=hist(d['name']);a=rng.multinomial(n,p,size=reps)
    cost=a@keys[:,0];size=(a@keys[:,1]).astype(int)
    H=np.sum(keys[:,1]==1)
    # Uniformly order the actual sampled flags. Keep screen costs and
    # prefix types coupled through their joint multinomial category.
    cases=np.zeros((reps,size.max()),dtype=int)
    rows,cols=np.nonzero(a[:,:H])
    labels=np.repeat(cols,a[rows,cols])
    offsets=np.r_[0,np.cumsum(size)]
    for i in range(reps):
        cases[i,:size[i]]=rng.permutation(labels[offsets[i]:offsets[i+1]])
    x=keys[cases,2];q=keys[cases,3]
    lead=(np.arange(size.max())<size[:,None]).astype(int)
    def step(i,j):
        m=x[i,j]
        fresh=rng.random(len(i))<q[i,j]
        a=rng.random(len(i))<m
        b=rng.random(len(i))<m
        np.add.at(cost,i,3+a.astype(int))
        lead[i,j]+=fresh.astype(int)-(a&b)
    for _ in range(L):
        step(*np.where((lead>0)&(lead<K)))
    s=np.sum(lead>0,axis=1)
    u=rng.random(reps)
    m=np.zeros(reps,int);c=np.full(reps,10**6)
    for val,r in d['rule'].items():
        z=0.
        for _,M,C,t in r:
            ix=(s==int(val))&(u>=z)&(u<z+t)
            m[ix]=M;c[ix]=C
            z+=t
    lead[(lead>0).cumsum(1)>m[:,None]]=0
    todo=np.where((cost<=2*B)&(c>0)&(c<=m))[0]
    while len(todo):
        a=lead[todo]
        j=np.where(a==0,10**7,a).argmin(1)
        step(todo,j)
        c[todo]-=lead[todo,j]==0
        todo=todo[(cost[todo]<=2*B)&(c[todo]>0)]
    return ((cost<=2*B)&(c==0)).mean()
if __name__=='__main__':
    for i in range(10):
        d=json.loads(Path(f'plan{i}.json').read_text())
        p=check(d,37738+i)
        target=float(next(csv.DictReader(open(f'result{i}.csv')))['multilevel'])
        z=(p-target)/np.sqrt(p*(1-p)/5000+target*(1-target)/20000)
        print(i,p,target,z,flush=True)
        assert abs(z)<4
