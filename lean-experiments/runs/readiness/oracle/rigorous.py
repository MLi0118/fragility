"""Integer polynomial majorants. Bernstein enclosure on whole cubes, no grid assumptions."""
import numpy as np
from math import comb
from itertools import product
from fractions import Fraction as F
from functools import lru_cache
from collections import defaultdict
from model import *
def add(*args):
    out=defaultdict(int)
    for arg in args:
        for k,v in arg.items():out[k]+=v
    return dict(out)
def mul(*args):
    p={(0,0,0):1}
    for arg in args:
        if type(arg)!=dict:p={k:v*int(arg) for k,v in p.items()}; continue
        r=defaultdict(int)
        for k,v in arg.items():
            for j,b in p.items():r[tuple(x+y for x,y in zip(k,j))]+=b*v
        p=dict(r)
    return p
def inv(p):return add(mul(1),mul(-1,p))
@lru_cache(None)
def basis(l,r,first,second):
    a={(1,0,0):1}
    u={} if l else {(0,1,0):1}
    v=mul(1) if r else {(0,0,1):1}
    q=add(mul(a,u),mul(inv(a),v))
    def row(x,t,active):
        z=inv(x);w=mul(x,z);s=inv(q)
        return [mul(2*(1-t),z,z),mul(2*(1-t),x,x,x),mul(4,w,s),mul(2,x,w,s),
             mul(3,w,q),mul(3,x,w,q),mul(q,w,z),mul(2*t,z),mul(2*t,x),
             mul(2*active,x,add(q,mul(-1,x,x)))]
    power=np.zeros((3,5,5,10),dtype=object)
    for d,(y,z) in enumerate(zip(row(u,l,first),row(v,r,second))):
        for (i,j,k),b in add(mul(a,y),mul(inv(a),z)).items():power[i,j,k,d]=b
    # Convert power to Bernstein coefficients with common denominator 2*2*12*12=576.
    for axis,N,f in [(0,2,2),(1,4,12),(2,4,12)]:
        mat=np.array([[comb(i,j)*f//comb(N,j) for j in range(N+1)] for i in range(N+1)],dtype=object)
        power=np.moveaxis(np.tensordot(mat,power,axes=(1,axis)),0,axis)
    return power
@lru_cache(None)
def half(n,side):
    left=np.array([[comb(i,j)*2**(n-i) for j in range(n+1)] for i in range(n+1)],dtype=object)
    return left[::-1,::-1] if side else left
def verify(d,top,maxnodes=200000):
    """d and top integral in same units. Certify d dot (cells,gain) <= top."""
    assert len(d)==10 and d[9]>=0
    todo=[]
    for l,r in product(range(2),repeat=2):
        for f,g in product(range(2-l if d[9] else 1),range(2-r if d[9] else 1)):
            b=basis(l,r,f,g)@np.array(list(map(int,d)),dtype=object)-int(top)*576
            todo.append(b)
    count=0
    while todo:
        b=todo.pop();count+=1
        if b.max()<=0:continue
        if count>maxnodes or b[::2,::4,::4].max()>0:return False,count
        # Cut along the axis contributing most to the Bernstein excess.
        axis=max(range(3),key=lambda j:np.abs(np.diff(b,2,axis=j)).max())
        n=b.shape[axis]-1
        for side in (0,1):
            c=np.moveaxis(np.tensordot(half(n,side),b,axes=(1,axis)),0,axis)
            todo.append(c)
    return True,count
def enclosure(d,guess,eps=2e-7):
    scale=10**12
    d0=[round(scale*s) for s in d]
    for i in range(30):
        upper=int(np.ceil(scale*(guess+eps*2**i)))
        ok,steps=verify(d0,upper)
        if ok:return (upper+2)/scale,steps
    raise ValueError('not enclosed')
if __name__=='__main__':
    from solver import fit
    for m in ('goedel','deepseek'):
        for tilt in [0,.025,.4,.65]:
            r=fit(tables(m)[0],tilt)
            h=1+tilt*r['m'][-1]
            print(m,tilt,r['gap'],enclosure(r['dual'],h))
