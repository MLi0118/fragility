"""Exact spot checks of constructions, failure modes and study planning."""
from independent import R,Q,U,rho,cdf,histories,monomials,apply,likelihood
from itertools import product
from math import prod
def check():
    for h in histories(4):
        weights={k:Q**len(k)*U**(sum(k)-len(k)) for k in monomials(h)}
        assert apply(weights,monomials(h))==likelihood(h)
    n=0
    for u,v,p in product([R(i,4) for i in range(5)],repeat=3):
        q=p*u+(1-p)*v
        for k,m in product(range(1,5),repeat=2):
            prob=0
            for states in product([0,1],repeat=k+1):
                z=[(u,v)[i] for i in states]
                mass=prod((p,1-p)[i] for i in states)
                prob+=mass*prod(z)*(1-z[0]**m)
                for i,x in enumerate(z):
                    prob+=mass*(1-x)*prod(z[:i]+z[i+1:])*sum(x**j for j in range(1,m+1))/m
            pi=q**k*(p*u*(1-u**m)+(1-p)*v*(1-v**m))
            assert 0<=prob<=1 and prob==R(k+m+1,m)*pi
            n+=1
        for x in (u,v):
            pi=q*x*(1-x*x)
            hit=q*(x*x*(1-x)+2*x*(1-x)*(R(3,4)+x/4))
            two=q*x*(1-x*x)+q*(1-x)*x+q*(1-x)*x*x
            assert hit==3*pi/2 and two==2*pi
    print(n,'construction checks and 291 path likelihood comparisons passed')
    # 80% of clusters always fail. The remaining 20% have X=Q=1/2.
    assert R(1,5)*R(1,8)>R(1,50)
    # Earlier proposed per-model plan and optional joint-power expansion.
    for n,k,b in [(805,16,1650),(1200,26,2460)]:
        p=R(20032,10**6)*R(3,2) if n==805 else R(3,100)
        size=cdf(n,k,p)
        overflow=(1+R(9,4)*rho)**n*R(2,3)**(2*b-4*n+1)
        power=cdf(n,k,R(3,2)*rho)-overflow
        assert size<R(1,20)
        print(n,'per-model size <=',float(size),'power >=',float(power),'joint >=',float(2*power-1))
if __name__=='__main__':check()
