"""Design a prospective diagnostic for the three simple Goedel witnesses."""
from engine import *
def pmf(name,t):
    w,x,q=worlds[name]
    flag=w*2*x*q*(1-x*x)
    px=binom.pmf(np.arange(2*t+1)[:,None],2*t,x)
    pq=binom.pmf(np.arange(t+1)[:,None],t,q)
    return ((px*(flag/flag.sum()))@pq.T).ravel()
def gatecost(name):
    w,x,q=worlds[name]
    # Half-unit cost per extra ending and one fresh attempt after acceptance.
    return w@(1.5+.5*(x*x*(1+x)+(1-x)**2+x*(1-x)*(2-x))+2*x*(1-x*x))/(w@(2*x*q*(1-x*x)))
def test(name,t,n,s,reps=25000):
    p=pmf(name,t)
    rng=np.random.default_rng(s)
    w=np.vstack([pmf(k,t) for k in ['P','Q','R']])
    lr=np.log(np.maximum(w[0],1e-290)/np.maximum(w[1:],1e-290))
    # Log floor only for simulation. The affinity calculation uses unmodified probabilities.
    a=rng.choice(len(p),size=(reps,n),p=p)
    z=lr[:,a].sum(axis=2)
    return np.mean(z.min(0)>=np.log(20))
if __name__=='__main__':
    rows=[]
    for t in [1,2,3,4,6,8,12,16,24,32,48,64,96,128]:
        p=pmf('P',t)
        aq,ar=[np.sqrt(p*pmf(k,t)).sum() for k in ['Q','R']]
        # At LR cutoff 20, each false pass under a named alternative is <=.05.
        # Union bound under P for falling below the cutoff is sqrt(20) sum affinity^n.
        n=1
        while np.sqrt(20)*(aq**n+ar**n)>.2:n+=1
        rows.append(dict(pairs=t,affinityQ=aq,affinityR=ar,flags=n,max_expected_cost=n*(2*t+max(map(gatecost,'PQR'))),P_16=test('P',t,16,99324+t),P_n=test('P',t,n,89221+t)))
    save('diagnostic.csv',rows)
    print(rows)
