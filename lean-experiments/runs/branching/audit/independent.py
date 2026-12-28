"""Standalone validation. Only stdlib and no original branching or LP code.

Each history is an ordered string of (prefix ID, failure bit). Price a complete
decision tree by charged path cost minus a linear functional of its hit law.
An exact recursion minimizes this price over the whole tree class.
"""
from fractions import Fraction as R
from math import comb
from itertools import product
from functools import lru_cache
from collections import Counter

Q=R(98,100)
U=R(994257,1000000)
B=1650
rho=R(11,1000)
def branches(h):
    # both repeated and unseen prefix choices, in order of first appearance
    for j in range(len({i for i,y in h})+1):
        yield h+((j,0),),h+((j,1),)

def histories(L):
    seq=[()]
    for h in seq:
        if len(h)<L:
            for u,v in branches(h):seq.extend([u,v])
    return seq

def path_cost(h):
    return R(len({i for i,y in h})+len(h),2)

def likelihood(h):
    # direct computation on the adverse workload without any moment arithmetic
    w=R(1)
    for j in {i for i,y in h}:
        b=[y for i,y in h if i==j]
        w*=Q/U*U**sum(b)*(1-U)**(len(b)-sum(b))+(1-Q/U)*(sum(b)==0)
    return w

def monomials(h):
    # inclusion-exclusion on the successful positions. m_j = E[X^j | T].
    out=Counter()
    for mask in product((0,1),repeat=sum(y==0 for _,y in h)):
        it=iter(mask)
        cnt=Counter(i for i,y in h if y or next(it))
        key=tuple(sorted(cnt.values()))
        out[key]+=(-1)**sum(mask)
    return out

def target(L):
    return {(1,1):1,(1,L-1):-1}

def apply(w,c):
    return sum(v*w.get(t,0) for t,v in c.items())

def negative_cost_mgf(h):
    return 1-R(21,20)**(4-int(2*path_cost(h)))

def price(L,w,charge=path_cost):
    def rec(h):
        costs=[rec(u)+rec(v) for u,v in branches(h)] if len(h)<L else []
        if h:
            base=charge(h)*likelihood(h)
            costs.extend([base,base-apply(w,monomials(h))])
        return min(costs)
    return rec(()),apply(w,target(L))

def cdf(n,k,p):
    a,b=p.numerator,p.denominator
    return R(sum(comb(n,j)*a**j*(b-a)**(n-j) for j in range(k+1)),b**n)

PRICES={
    3:[{():-2973769,(1,):-991256,(1,2):-495628,(2,):-495628},
       {():-5846231,(1,):-1948744,(1,2):-974372,(2,):-974372}],
    4:[{():-11871950,(1,):-2967987,(1,1,2):-492826,(1,2):-492826,(1,3):-988410,(2,):-1976820,(2,2):-985596,(3,):-988410},
       {():-23060900,(1,):-5765225,(1,1,2):-959032,(1,2):-959032,(1,3):-1920822,(2,):-3841645,(2,2):-1918008,(3,):-1920822}]}

@lru_cache(None)
def threshold_witness(n,k):
    # Only used to propose a rational witness, then checked by exact sums.
    left,right=0.0,1.0
    for _ in range(32):
        p=(left+right)/2
        if sum(comb(n,i)*p**i*(1-p)**(n-i) for i in range(k+1))>0.05:left=p
        else:right=p
    val=R(int(left*10**7)-1,10**7)
    assert 0<val<1 and cdf(n,k,val)>R(1,20)
    return val

TILTED=[
    {():-1215860,(1,):-303965,(1,1,2):-50494,(1,2):-50494,(1,3):-101238,(2,):-202477,(2,2):-100983,(3,):-101238},
    {():-2144414,(1,):-536104,(1,1,2):-89184,(1,2):-89184,(1,3):-178618,(2,):-357236,(2,2):-178363,(3,):-178618}]
def exclude(L,upper,tilt=False,relax=False):
    print('cap',L,'ordered histories',len(histories(L)))
    planes=[]
    assert not tilt or L==4
    for w in (TILTED if tilt else PRICES[L]):
        b,s=price(L,{k:R(v,10**6) for k,v in w.items()},negative_cost_mgf if tilt else path_cost)
        assert s>0
        print('  transformed cost >=' if tilt else '  cost >=',float(b),'+',float(s),'* a')
        planes.append((b,s))
    assert 0<Q<U**2<U<1 and Q**2*(1-U**2)<rho
    tau=R(2003216,10**8) if L==4 else R(1005051,10**8)
    assert 0<tau<R(1,4)
    assert (tau-4*tau**3 if L==4 else 2*tau-tau**2)>R(1,50)
    if relax:
        assert L==4
        x=R(103,1000)
        q=R(77091489,10**8)
        assert 0<x<q<1
        assert x*(1-q)/(1-x)*(q-x*x)>R(1,50)
        tau=q*x*(1-q)*(1+x)
        assert tau<R(20064,10**6)
    maxa=R(L,L-2)
    prob=Q**2*(1-U**(L-2))
    assert cdf(1000,40,tau*maxa)>R(1,20)
    count=Counter()
    def cover(low,high,k):
        # For every N in this interval, the largest N is easiest to calibrate.
        p=threshold_witness(high,k)
        a=p/tau
        if a>=maxa:
            count['invalid']+=high-low+1
            return
        # The smallest N gives both the greatest power and most affordable cost.
        r=low-k
        assert r>0
        p=R(int(prob*a*10**8),10**8)
        if cdf(low,k,p)<upper:
            count['power']+=high-low+1
            return
        lower=max(b+s*a for b,s in planes)
        if tilt:
            # Conditional bound on E[z^(4-2C)], z=21/20.
            m=min(1-lower,R(21,20)**2)
            assert m>0
            by_cost=R(21,20)**(2*B-4*r)*m**r < upper
        else:
            gap=r*lower-B
            z=2*gap**2/(r*(L-1)**2)
            by_cost=gap>0 and upper*sum(z**i/R(d) for i,d in enumerate([1,1,2,6,24]))>1
        if by_cost:
            count['budget']+=high-low+1
            return
        assert low!=high,(L,k,low,float(a),float(cdf(low,k,p)),float(lower))
        mid=(low+high)//2
        cover(low,mid,k)
        cover(mid+1,high,k)
    for k in range(40):cover(k+1,1000,k)
    assert sum(count.values())==39220
    print('  excluded',dict(count),'upper',float(upper))

def confirm_plan():
    tau=R(20032,10**6)
    assert tau-4*tau**3<R(1,50)
    p=cdf(805,16,R(3,2)*tau)
    p_plain=cdf(805,16,R(3,100))
    assert p<R(1,20)<p_plain
    overflow=(1+R(9,4)*rho)**805*R(2,3)**81
    power=cdf(805,16,R(3,2)*rho)-overflow
    print('805 size at slightly relaxed null',float(p),'uncorrected',float(p_plain),
          'overflow <=',float(overflow),'power >=',float(power))
    assert power>R(81626,100000)
    alt_size=cdf(806,16,R(3,100))
    alt_power=cdf(806,16,R(3,2)*rho)-(1+R(9,4)*rho)**806*R(2,3)**77
    print('806 uncorrected size bound',float(alt_size),'power >=',float(alt_power))
    assert alt_size<R(1,20) and alt_power>R(8149,10000)

def stronger_calibration():
    # 5.6*(.01+x^2)-x-x^2 has negative discriminant.
    c=R(28,5)
    a=R(1,100)
    assert 4*(c-1)*c*a>1
    pi0=(1+a)/50-c*a*a/4
    assert pi0==R(2006,10**5)
    amp=R(14972,10000)
    size=cdf(805,16,amp*pi0)
    power=cdf(805,16,amp*rho)-(1+R(9,4)*rho)**805*R(2,3)**81
    print('sharper null calibration',float(size),'power >=',float(power))
    assert size<R(1,20) and power>R(81816,100000)
    # The larger class still requires the untruncated count test to control size.
    def law(x,q):
        assert 0<x<q<1
        return x*(1-q)/(1-x)*(q-x*x),q*x*(1-q),q*x*(1-q)*(1+x)
    g0,e0,_=law(R(89,100),R(987,1000))
    _,e1,pi1=law(R(1,20),R(71,100))
    assert g0>R(1,50) and pi1<=rho
    lr2=(1+3*(e0-e1)**2/(e0*(1-3*e0)))**1000
    assert lr2/20<R(28,100)**2
    print('3-call broader class Cauchy-Schwarz upper',(float(lr2)/20)**.5)

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run without Python optimization to enable assertion checks')
    confirm_plan()
    exclude(3,R(777,1000))
    exclude(4,R(835,1000))
    exclude(4,R(8179,10000),tilt=True)
    stronger_calibration()
    exclude(4,R(8196,10000),tilt=True,relax=True)
