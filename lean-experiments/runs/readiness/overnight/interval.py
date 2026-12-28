"""Second calibration using polynomial division. Verify rounded endpoint at a rational margin."""
from data import *
from scipy.optimize import brentq
from math import gcd
def check(n,a,b,c,p,q,largest=True):
    assert 0<2*p<=q and a>=b>0
    # z holds truncated coefficients of ((q-p)+p X^a)^(n-j) ((q-2p)+2p X^b)^j
    z=[0]*(c+1)
    for k in range(min(c//a,n)+1):
        z[a*k]=comb(n,k)*p**k*(q-p)**(n-k)
    best=sum(z);j0=0
    for j in range(1,n+1):
        for i in range(c+1):
            if i>=a:z[i]-=p*z[i-a]
            if z[i]:
                z[i],r=divmod(z[i],q-p)
                assert not r
        for i in range(c,-1,-1):
            z[i]=(q-2*p)*z[i]+(2*p*z[i-b] if i>=b else 0)
        total=sum(z)
        if (total>best if largest else total<best):best=total;j0=j
    return best,q**n,j0
def run():
    s=read(D/'freeze.json')
    d=read(D/'decision.json')
    n,a,b,c=s['n'],s['a'],s['b'],d['points']
    v,den,j=check(n,a,b,c,1,25)
    assert j==d['worst_j'] and d['p_bound']==v/den
    print('recomputed',v/den,j,flush=True)
    hi=brentq(lambda p:max(tri_curve(n,a,b,c,p))-.05,1e-6,.499999)/2
    print('floating upper',hi,flush=True)
    p=int(np.ceil(hi*10000));q=5000
    h=gcd(p,q)
    z,den,j=check(n,a,b,c,p//h,q//h)
    assert 20*z<=den
    print('verified upper',p/10000,z/den,j)
    tab=read(D/s['table'])
    y=np.array([int(row['raw']) for row in csv.DictReader((D/'test-scores.csv').open())])/tab['scale']
    mass=np.ones(1)
    for u in y[y>0]:
        kernel=np.zeros(a+1)
        kernel[a],kernel[b],kernel[0]=quant(u)
        mass=np.convolve(mass,kernel)
    assert abs(mass.sum()-1)<1e-10
    print('pass probability conditional on scores',mass[:s['cut']+1].sum(),
          'ticket range',np.nonzero(mass)[0][[0,-1]],'expected',np.arange(len(mass))@mass)
    print('hypothetical worst ticket tail',tri_curve(n,a,b,int(np.nonzero(mass)[0][-1])).max())
if __name__=='__main__':run()
