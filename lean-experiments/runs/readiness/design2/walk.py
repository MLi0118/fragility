import json, numpy as np
from pathlib import Path
from scipy.stats import binom
D=Path(__file__).resolve().parent
fits=json.loads((D.parent/'oracle/fits.json').read_text())
def load(label,kind='mle'):
    if kind in ['low','high']:
        z=json.loads((D.parent/'oracle/finite.json').read_text())[label][kind]
        w=np.array(z['nums'])/1888
    else:
        z=fits[label][kind]
        w=np.array(z['weights'])
    a,l,h,tl,th=np.array(z['pts']).T
    l=l*(1-tl);h=h*(1-th)+th
    Q=a*l+(1-a)*h
    a,x,q=np.r_[a*w,(1-a)*w],np.r_[l,h],np.tile(Q,2)
    keep=a>1e-12
    return a[keep]/a[keep].sum(),x[keep],q[keep]
def base(z):
    w,x,q=z
    return w@(x*np.maximum(q-x*x,0)),w@(x*(1-x*x)*q)
def gate(z):
    w,x,q=z
    return w@(1.5+.5*x*x+x*(1-x)*(2+x+.25*q))
def upper(z,k):
    w,x,q=z
    p=q*(1-x*x)
    d=(1-q)*x*x
    r=np.minimum(p,d)/np.maximum(np.maximum(p,d),1e-30)
    return w@(x*np.maximum(p,d)*r**k/np.sum(r[:,None]**np.arange(k),axis=1))+base(z)[0]
def initial(x,q,m):
    # rows 0/1 mark clean or flagged, charges in half-units
    a=np.zeros((2,8))
    def ref(c,w):
        a[0,c+2]+=w*(1-q)
        a[1,c+2]+=w*q
    same=x*x
    two=(1-x)**2
    split=2*x*(1-x)
    if m in (2,3):
        a[0,3]+=two
        if m==2:a[0,3]+=same
        else:
            a[0,4]+=same*x
            ref(4,same*(1-x))
        f=1/2 if m==2 else 1/4
        a[0,5]+=split*(1-q)
        a[1,5]+=split*q*(1-f)
        a[0,6]+=split*q*f*(1-x)
        a[1,6]+=split*q*f*x
    elif m==4:
        # SS uses a designated third. FF needs >=1 success. Split uses a fair coin.
        a[0,4]+=two*(1-x)
        ref(4,two*x)
        ref(4,same*(1-x))
        a[0,5]+=same*x*x
        ref(5,same*x*(1-x))
        ref(3,split*.5)
        ref(4,split*.5*x)
        ref(5,split*.5*(1-x)*x)
        a[0,5]+=split*.5*(1-x)**2
    else:raise ValueError(m)
    assert abs(a.sum()-1)<1e-12 and abs(a[1].sum()-m/2*x*(1-x*x)*q)<1e-12
    return a
def dist(z,m,k,L,err=0):
    # k stops on lead k, L caps comparisons after flag. Optional unresolved
    # probability per requested verdict. Charge full attempt, force hit.
    assert 1<=k<=L+1
    n=8+4*L
    out=np.zeros((2,n))
    for w,x,q in zip(*z):
        a=initial(x,q,m)
        if err:
            # Recompute including per-call errors using explicit tree
            a=noisy_gate(x,q,m,err)
        out[0,:8]+=w*a[0]
        v=np.zeros((k+1,n))
        v[1,:8]=w*a[1]
        if k>1:
            # compare one fresh with two endings, skip second on first success
            e=1-err
            for i in range(L):
                r=8+4*i
                t=v[1:k,:r].copy()
                v[1:k,:r]=0
                if err:
                    out[1,2:r+2]+=err*t.sum(0)
                    out[1,3:r+3]+=e*err*t.sum(0)
                    out[1,4:r+4]+=e**2*x*err*t.sum(0)
                for c,y in [(3,(1-x)*e**2),(4,x*(1-x)*e**3)]:
                    v[2:k+1,c:c+r]+=t*(y*q)
                    v[1:k,c:c+r]+=t*(y*(1-q))
                v[1:k,4:r+4]+=t*(e**3*x*x*q)
                v[:k-1,4:r+4]+=t*(e**3*x*x*(1-q))
        out[0]+=v[0]
        out[1]+=v[1:].sum(0)
    assert abs(out.sum()-1)<2e-11
    if not err:assert upper(z,k)-1e-11<=out[1].sum()/(m/2)<=base(z)[1]+1e-11
    return out/out.sum()
def noisy_gate(x,q,m,err):
    a=np.zeros((2,8))
    def call(c,w,fresh,f):
        c+=1+fresh
        a[1,c]+=w*err
        for y in [0,1]: f(c,w*(1-err)*((q if fresh else x) if y else (1-(q if fresh else x))),y)
    def finish(c,w,y):a[y,c]+=w
    def ref(c,w):call(c,w,1,finish)
    def pair(c,w,f):
        if f==0:
            if m==4:call(c,w,0,lambda c,w,y:ref(c,w) if y else finish(c,w,0))
            else:finish(c,w,0)
        if f==2:
            def after(c,w,y):
                if y and m==4:call(c,w,0,lambda c,w,y:finish(c,w,0) if y else ref(c,w))
                elif y:finish(c,w,0)
                else:ref(c,w)
            if m==2:finish(c,w,0)
            else:call(c,w,0,after)
        if f==1:
            if m==4:
                ref(c,w/2)
                call(c,w/2,0,lambda c,w,y:ref(c,w) if y else call(c,w,0,lambda c,w,y:ref(c,w) if y else finish(c,w,0)))
            else:
                def after(c,w,y):
                    b=(.5 if m==2 else .25)*y
                    finish(c,w*(1-b),y)
                    if b:call(c,w*b,0,finish)
                call(c,w,1,after)
    a[1,2]+=err
    for y in [0,1]:call(2,(1-err)*(x if y else 1-x),0,lambda c,w,t:pair(c,w,t+y))
    return a

def cost(d):return d.sum(0)@np.arange(d.shape[1])/2
if __name__=='__main__':
    for label in ['goedel-0','deepseek-0']:
        z=load(label)
        for m in [2,3,4]:
            for k,L in [(1,0),(2,16),(3,16),(3,96),(4,128)]:
                d=dist(z,m,k,L)
                print(label,m,k,L,'upper pp',round(d[1].sum()*200/m,4),'cost',round(cost(d),4))
