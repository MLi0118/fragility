"""Exploratory paired calculations integrating screen order and decision randomization."""
from compare import *
from robust import powerbatch
def boundary(n):
    k=int(binom.ppf(.05,n,.04))
    return k,(.05-binom.cdf(k-1,n,.04))/binom.pmf(k,n,.04)
def binary(n,p):
    k,u=boundary(n)
    return binom.cdf(k-1,n,p)+u*binom.pmf(k,n,p)
def baselines(d,t):
    f=flag(d,'all')
    if f!=1:return [float(f<0)]*3
    z=counts(d,t)
    assert z is not None
    # Uniform conditional order includes a new random assignment of the four screen roles.
    return [float(ordered_coeff(t,*z)/coeff(t,*z)[1]),(0.5 if d['k']==1 else 1.)*int(not path(d,t)),float(value(d,t))]
def probs(y):
    return np.column_stack([np.maximum(0,2*y-1),2*np.minimum(y,1-y)])
def cost(d,tab,ticket,order):
    if flag(d,'all')!=1:return 0
    t=tab['t'];m=t+1;M=2*t+4
    table=np.array(tab['values']).reshape(m+1,M+1)
    scale=tab['scale']
    def out(a):return int(ticket<2*a)+int(ticket+scale<2*a)
    k,h=1,d['k'];paid=0;a,b=t,2*t
    for j in range(t):
        for i in order:
            cells=table[k:k+a+1,h:h+b+1]
            if out(cells.min())==out(cells.max()):
                assert out(table[counts(d,t)])==out(cells.min())
                return paid
            u=d['tape'][j][i];assert u!=-1
            if i==0:k+=u;a-=1;paid+=1
            else:h+=u;b-=1;paid+=.5
    return paid
def run(tag,ds):
    t=8;tab=read(D/'table-8-all-0.18.json')
    work=2.5*len(ds)+sum(d['k'] in [1,2,3] for d in ds)
    if tag=='test':
        r=read(D/'test'/'tickets.json')
        print('exact decision with partial work',[(order,work+sum(cost(d,tab,x,order) for d,x in zip(ds,r))) for order in [(0,1,2),(1,2,0)]])
    r=np.random.default_rng(31498)
    ys=empirical(ds,t,'all','0.18')
    a=np.array([baselines(d,t) for d in ds])
    # paired row bootstrap with unobserved role permutations integrated
    b=np.column_stack([a[:,:2],probs(a[:,2]),probs(ys)])
    v=b[b.sum(1)>0]
    mass=np.ones(len(v)+1)/len(b);mass[-1]=1-mass[:-1].sum()
    boot=(r.multinomial(len(b),mass,size=6000)[:,:-1]@v)/len(b)
    q=np.vstack([b.mean(0),boot])
    print(tag,'probability parameters',q[0])
    res=[]
    for n in [480,600,722,840,1200,1680]:
        c=cutoff(n,20,9)
        ordinary=binary(n,q[:,0]);fixed=binary(n,q[:,1])
        simple=powerbatch(n,c,q[:,2],q[:,3])
        new=powerbatch(n,c,q[:,4],q[:,5])
        for name,ref in [('order-averaged',ordinary),('gate-averaged',fixed),('closed',simple)]:
            diff=new-ref
            left,right=np.quantile(diff[1:],[.025,.975])
            res.append(dict(tag=tag,n=n,baseline=name,power=ref[0],fitted=new[0],diff=diff[0],lo=left,hi=right))
            if n==722:print(name,round(ref[0],4),round(new[0],4),'diff + bootstrap',np.round([diff[0],left,right],4))
    return res
if __name__=='__main__':
    save('paired.csv',sum([run(tag,records(tag)) for tag in ['dev','test']],[]))
