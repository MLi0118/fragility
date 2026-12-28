"""Check exact identities, derivative signs, rational enclosure and discrete nested optimizers."""
import sympy as s
import numpy as np
from stress import extremal
r=s.Symbol('r')
a=r**2*(3-2*r)
D=a*a-(1-a)*2*r**3
b=5*r*r-r
q=D+(1-a)*b
g=(1-q)*(b-q)
p=8*r**3-16*r**2+2*r+3
mid=2*r**3*(1-a)
def same(f,h):assert s.expand(f-h)==0
same(D.diff(r),b*a.diff(r))
same(q-a,r*(r-1)**2*(2*r-1)*(2*r+1))
same(q.diff(r),(r-1)**2*(2*r+1)*(10*r-1))
same(g.diff(r),r**2*(r-1)**2*(2*r+1)*(10*r-1)*p)
same(mid.diff(r),6*r**2*(r-1)*(4*r**2-r-1))
assert s.count_roots(p,s.Rational(1,2),1)==1
def enclosure(f,u,v):
    lo=hi=0
    for y in s.Poly(f,r).all_coeffs():
        lo,hi=min(lo*u,lo*v)+y,max(hi*u,hi*v)+y
    return lo,hi
for name,fn,der,limit in [('expanded',g,p,158954),('midpoint',mid,1+r-4*r*r,154922)]:
    u,v=s.Rational(1,2),s.Integer(1)
    for i in range(75):
        j=(u+v)/2
        if der.subs(r,j)>0:u=j
        else:v=j
    assert der.subs(r,u)>0>der.subs(r,v)
    low,high=enclosure(fn,u,v)
    assert limit-1<low*10**6<high*10**6<limit
    print(name,'r, q, max',float(u),float((q if fn==g else a).subs(r,u)),float(low),'enclosed width',float(high-low))
for d in [10,20,40,80]:
    f=np.linspace(0,1,d+1)
    Q,Z,X=np.meshgrid(f,f,f,indexing='ij')
    for name,Y,limit in [('expanded',np.maximum(0,X*(Q-np.minimum(Z,X**2))),.158954),('midpoint',np.maximum(0,X*(Q-X**2)),.154922)]:
        val,law=extremal(Y)
        assert val<limit
        print(d,name,val,law)
