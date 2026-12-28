"""Exact arithmetic checks for the uniform power bracket in REPORT.md."""
from power import Graph,keys,np,law,failed,pops,cost,binom,beta,save,details,power,pi,mc
from sparse_moment_bounds import bernstein_rows
from fractions import Fraction as F
from math import comb

def cdf(n,k,p):
    # Exact rational binomial lower tail, short recurrence on numerators.
    a,b=p.numerator,p.denominator-p.numerator
    z=1
    for i in range(1,k+1):
        z=z*b+comb(n,i)*a**i
    return F(z*b**(n-k),(a+b)**n)
def robust():
    g=Graph(4)
    # Stop on two successes. After two failures draw a suffix, check reference
    # only on a pass. After a split, check reference, then use the 3/4 rule.
    x=details(g,law(pops['moderate']),1.5)[-1]
    X=np.rint(2*x).astype(int)
    assert (X>=0).all() and np.array_equal(g.flow@X,2*g.rhs)
    assert np.array_equal(g.hit@X,3*pi)
    # Verify the entire cost polynomial.
    d=np.einsum('ickj,j->kc',g.end,X)
    coef=d@np.array([F(3,2)**(j-4)-1 for j in range(9)])/2
    wanted={'':F(-1,3),'1':F(5,3),'11':F(3,8),'2':F(-1,12),'21':F(-3,8),'3':F(-5,4)}
    assert all(v==wanted.get(k,0) for k,v in zip(keys,coef))
    # 24 times (1 + 9 pi /4 - E[(3/2)^(2C-4)]).
    KS=('1','11','2','21','3','31')
    c=[8,-40,45,2,9,30,-54]
    assert min(sum(v*w for v,w in zip(c,row)) for row in bernstein_rows(KS,24))>=0
    rho=F(11,1000)
    h=F(20032,10**6)
    assert h-4*h**3<F(1,50)
    size=cdf(805,16,F(3,2)*h)
    assert size<F(1,20)
    overflow=(1+F(9,4)*rho)**805*F(2,3)**80
    lo=cdf(805,16,F(3,2)*rho)-overflow
    assert lo>F(81626,100000)
    print('size <=',float(size),'overflow <=',float(overflow),'power >=',float(lo))
    rows=[]
    for name,pop in pops.items():
        prob=g.dist(law(pop))@X/2
        rows.append(dict(case=name,N=805,k=16,mean_cost=cost(prob),power=power(prob,805,16)[-1],mc=mc(prob,805,16,1650)))
    save('fixed.csv',rows)

def supports(g,q,x):
    # Single adverse theorem type, prefix law on {0,x}, mean q.
    m=[q**len(k)*x**(sum(map(int,k))-len(k)) for k in keys]
    objective=[sum(F(int(t)*c,2)*v for c,row in enumerate(a) for t,v in zip(row,m) if t)
               for a in g.end.sum(0).transpose(2,0,1)]
    A=np.vstack([g.flow,g.hit])
    lines=[]
    for a in (1.25,1.75,2.5) if g.L==3 else (1.25,1.75):
        res=g.solve(np.array(objective,float),a)
        y=[F(round(z*10**8),10**8) for z in res.eqlin.marginals]
        err=max([F(0)]+[sum(int(c)*v for c,v in zip(row,y) if c)-t for row,t in zip(A.T,objective)])
        # Sum of realization weights over all actions at depth j is <= 2^j.
        slope=sum(int(c)*v for c,v in zip(g.target,y[-len(keys):]))
        assert slope>=0
        lines.append((y[0]-(2**(g.L+1)-1)*err,slope))
    return lines,m[keys.index("11")]-m[keys.index(str(g.L-1)+"1")]

def ceiling(L):
    q=F(98,100); x=F(994257,10**6)
    assert q<x*x and q*q*(1-x*x)<F(11,1000)
    lines,rate=supports(Graph(L),q,x)
    th=F(200322,10**7) if L==4 else F(100506,10**7)
    assert (th-4*th**3 if L==4 else th*(2-th))>F(1,50)
    maxa=F(L,L-2)
    assert cdf(1000,40,maxa*th)>F(1,20)
    upper=F(835,1000)
    assert F(1,1)/(1+F(182,1000)+F(182,1000)**2/2)<upper
    done=0
    for k in range(40):
        # N ranges below the first potentially admissible count are excluded
        # by one integer CDF check, via monotonicity.
        start=1001
        while start>k+1 and binom.cdf(k,start-1,float(th*maxa))<=.05:start-=1
        assert cdf(start-1,k,th*maxa)>F(1,20)
        ns=np.arange(start,1001)
        # SciPy only proposes candidate rational thresholds.
        guesses=beta.isf(.05,k+1,ns-k)
        for n,t in zip(ns,guesses):
            n=int(n)
            lower=F(int(t*10**7)-1,10**7)
            assert cdf(n,k,lower)>F(1,20)
            a=lower/th
            c=max(y+s*a for y,s in lines)
            R=n-k
            extra=R*c-1650
            if extra>0 and extra**2>=F(91,1000)*R*(L-1)**2:continue
            # Round down before computing an exact upper tail probability for passage.
            p=F(int(rate*a*10**7),10**7)
            assert cdf(n,k,p)<upper,(n,k,p)
            done+=1
    print('L',L,'power < 83.5%, exact remaining count checks',done)
if __name__=='__main__':
    robust()
    ceiling(3)
    ceiling(4)
