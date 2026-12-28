"""Checks for the multi-action score, signed lower proxy and path dependence."""
from scores import *
from collections import Counter
from itertools import product
import numpy as np
from scipy.stats import binom
def v(m,M,k,h,l):
    return F(k,m)*(1-F(comb(M-h,4),comb(M,4))-F(comb(h,4),comb(M,4))*F(l,m))
def witness(t,k,h,l,wide=True):
    # Set aside one B, three midpoint indicators and one E. Original X0 must fail.
    m=t+1;M=2*t+4
    out=F(0)
    if not v(m,M,k,h,l):return out
    for b,r,z in product(range(2),range(3),range(2)):
        if not (0<=k-b<=t and 0<=h-1-r<=M-3 and 0<=l-z<=t):continue
        weight=F(comb(t,k-b)*comb(2,r)*comb(M-3,h-1-r)*comb(t,l-z),comb(m,k)*comb(M,h)*comb(m,l))
        actions=[F(k-b,t),F(comb(h-1-r,2),comb(M-3,2))]
        if wide:actions.append(F(l-z,t))
        a=actions.index(min(actions))
        out+=weight*(b-[b,int(r==2),z][a])
    return out/v(m,M,k,h,l)
def exhaustive(t):
    m=t+1;M=2*t+4
    trig=Counter();signed=Counter()
    for y in product(range(2),repeat=m+M+m):
        q=y[:m];x=y[m:m+M];z=y[m+M:]
        k,h,l=key=sum(q),sum(x),sum(z)
        gate=q[0] and (0<sum(x[:4])<4 or sum(x[:4])==4 and z[0]==0)
        trig[key]+=int(gate)
        # Independent definition of the held-out rule
        if t:
            box=[F(sum(q[1:]),t),F(comb(sum(x[3:]),2),comb(M-3,2)),F(sum(z[1:]),t)]
            action=box.index(min(box))
            signed[key]+=x[0]*(q[0]-[q[0],x[1]*x[2],z[0]][action])
    for (k,h,l),num in trig.items():
        d=comb(m,k)*comb(M,h)*comb(m,l)
        assert v(m,M,k,h,l)==F(num,d)
        if t:assert witness(t,k,h,l)*num==signed[k,h,l]
    print('exhaustive',t,2**(2*m+M),'strings')
def run():
    for t in range(3):exhaustive(t)
    t=8;m=t+1;M=2*t+4
    y=np.zeros((m+1,M+1,m+1,4))
    low=[];hi=[]
    for k,h,l in np.ndindex(y.shape[:3]):
        gate=v(m,M,k,h,l)
        u=multi(k,h,l)
        d=F(k*h,m*M)-F(comb(h,3),comb(M,3))
        e=F(h*(k-l),m*M)
        assert gate*u==max(0,d,e)
        a=witness(t,k,h,l)
        b=witness(t,k,h,l,False)
        low.append(min(a,b));hi.append(max(a,b))
        y[k,h,l]=[gate*u,gate*a,gate*b,gate]
    print('lower score range',min(low),max(hi))
    # Independent x,z,q grid, stricter than martingale-constrained conditional laws.
    grid=np.linspace(0,1,21)
    prob=lambda n:binom.pmf(np.arange(n+1)[None,:],n,grid[:,None])
    vals=np.einsum('ik,jh,ol,khld->ijod',prob(m),prob(M),prob(m),y,optimize=True)
    q,x,z=np.meshgrid(grid,grid,grid,indexing='ij')
    wide=x*(q-np.minimum(np.minimum(q,x*x),z))
    mid=x*np.maximum(0,q-x*x)
    assert (vals[...,0]>=wide-1e-11).all() and (vals[...,1]<=wide+1e-11).all() and (vals[...,2]<=mid+1e-11).all()
    print('grid',wide.size,'worst upper slack',np.min(vals[...,0]-wide),'max bias',np.max(vals[...,0]-wide))
    print('closed vs fitted, counterexample search on all feasible constant-x=q sites')
    from theory import ordered_coeff
    vec=np.zeros((m+1,M+1))
    for k,h in np.ndindex(vec.shape):
        den=F(k,m)*(1-F(comb(h,4)+comb(M-h,4),comb(M,4)))
        vec[k,h]=den*binary(k,h)-ordered_coeff(t,k,h)
    gap=prob(m)@vec@prob(M).T
    best=-1;pair=None
    for i in range(1,20):
        for j in range(i+1):
            for k in range(i+1,21):
                diff=((k-i)*gap[i,j]+(i-j)*gap[i,k])/(k-j)
                if diff>best:best=diff;pair=(i,j,k)
    print('max feasible fitted minus ordered',best,pair)
if __name__=='__main__':run()
def counterexample():
    # One theorem, q=.8 with a two-atom prefix distribution satisfying E[x]=q.
    from theory import ordered_coeff
    q=F(4,5)
    pmf=lambda p,n,k:comb(n,k)*p**k*(1-p)**(n-k)
    vals=[F(0)]*4
    for x,w in [(F(2,5),F(1,3)),(F(1),F(2,3))]:
        vals[0]+=w*2*x*max(0,q-x*x)
        for k,h in product(range(10),range(21)):
            mass=w*pmf(q,9,k)*pmf(x,20,h)
            num=max(0,2*(F(k*h,180)-F(comb(h,3),comb(20,3))))
            g=F(k,9)*(1-F(comb(h,4)+comb(20-h,4),comb(20,4)))
            vals[1]+=mass*num
            vals[2]+=mass*ordered_coeff(8,k,h)
            vals[3]+=mass*g*binary(k,h)
    print('target, closed, ordered, fitted in pp',[float(50*u) for u in vals])
    assert vals[0]<=vals[1]<=vals[2]<vals[3]
    print('fitted minus ordered exact',vals[3]-vals[2])
if __name__=='__main__':counterexample()
