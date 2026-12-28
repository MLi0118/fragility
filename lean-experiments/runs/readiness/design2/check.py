"""Separate checks of type I calibration, limits and finite witnesses."""
from optimize import *
from fractions import Fraction as F
from math import comb,ceil
from decimal import Decimal,localcontext
def nominal(n,j,m):
    return 20*sum(comb(n,i)*m**i*(100-m)**(n-i) for i in range(j+1))<=100**n
def rational(s):return F(str(s))
def law(pts,weights,m):
    out=[F(0)]*(2*(m+3)+1)
    den=sum(weights)
    for p,mass in zip(pts,weights):
        if not mass:continue
        a,l,h,t,u=map(rational,p)
        assert t in (0,1) and u in (0,1) and all(0<=z<=1 for z in (a,l,h)) and mass>0
        l=l*(1-t);h=h*(1-u)+u;q=a*l+(1-a)*h
        for x,r,y in [(l,t,a),(h,u,1-a)]:
            row=[(1-r)*comb(m,i)*x**i*(1-x)**(m-i) for i in range(m+1)]+[r*(1-x),r*x]
            v=[j*b for j in row for b in (q,1-q)]+[x*max(0,q-x*x)]
            for i,z in enumerate(v):out[i]+=z*y*mass/den
    assert sum(out[:-1])==1
    return out
def decimal(u):
    return Decimal(u.numerator)/Decimal(u.denominator)
def finite():
    out=[]
    for key,z in json.loads((D/'shallow.json').read_text()).items():
        name,m=key.split('_');m=int(m)
        v=fits[name]['mle']
        p=law(v['pts'],list(map(rational,v['weights'])),m)
        w=np.array(z['w'])*1888
        n=np.floor(w).astype(int);n[np.argsort(n-w)[:1888-sum(n)]]+=1
        q=law(z['pts'],list(map(int,n)),m)
        if q[-1]<F(1,50):
            # Change one theorem and recompute the entire bound.
            i=max(range(len(n)),key=lambda i:n[i])
            j=max(range(len(n)),key=lambda j:law([z['pts'][j]],[1],m)[-1])
            n[i]-=1;n[j]+=1;q=law(z['pts'],list(map(int,n)),m)
        assert q[-1]>=F(1,50) and sum(n)==1888
        with localcontext() as ctx:
            ctx.prec=60
            kl=sum(decimal(x)*decimal(x/y).ln() for x,y in zip(p[:-1],q[:-1]) if x)
            # round up to next multiple of 1e-8
            top=ceil(kl*10**8)+1
            threshold=(Decimal(4)*Decimal(16).ln()+(Decimal(4)/19).ln())/5
            assert threshold>Decimal('1.9064')
            need=ceil(F(19064*10000,top))
            out.append(dict(world=name,endings=m,multiplicities=' '.join(map(str,n)),G=float(p[-1]),nullG=float(q[-1]),
                  divergence=str(kl),upper=top/1e8,min_blocks=need,min_B=need*(m+3)/2))
    save('bounds.csv',out)
def check():
    for m in [2,3,4]:
        for n,k in plans(m,4000):
            assert nominal(n,k,m) and not nominal(n-1,k,m)
    print('All serial and queue thresholds verified by exact binomial sums.')
    for x in np.linspace(0,1,6):
        for q in np.linspace(0,1,6):
            z=np.ones(1),np.array([x]),np.array([q])
            for m in [2,3,4]:
                assert np.allclose(initial(x,q,m),noisy_gate(x,q,m,0),atol=1e-13,rtol=0.)
                p=q*(1-x*x);d=x*x*(1-q)
                y=np.ones(1)
                for n in range(1,9):
                    y=np.convolve(y,[d,1-p-d,p])
                    target=x*(y[n+1:]@np.arange(1,n+1))/n
                    got=dist(z,m,n,n-1)[1].sum()*2/m
                    assert abs(got-target)<1e-12
                    # Symmetric gambler's ruin formula, no self-loops.
                    if p*d>0 and n>1:
                        A=np.diag([p+d]*(n-1))-np.diag([p]*(n-2),1)-np.diag([d]*(n-2),-1)
                        Y=np.linalg.inv(A)
                        assert abs(upper(z,n)-x*p*p*Y[0,-1])<1e-11
                        assert p*Y[0].sum()<=n-1+1e-10
    print('Gate, ballot, gambler and expected work checks passed.')
    for label in ['goedel-0','deepseek-0']:
        z=load(label)
        assert abs(gate(z)-cost(dist(z,3,1,0)))<1e-12
        for m,k,L in [(3,1,0),(4,4,32),(4,2,96)]:
            d=dist(z,m,k,L)
            N,j=plans(m,4000)[2]
            v=np.ones(1)
            y=cdf(d,N,j)
            # Independent sequential polynomial convolution to target R
            R=N-j
            for _ in range(R):v=np.convolve(v,d[0])
            pdf=np.zeros(len(y))
            for i in range(j+1):
                r=min(len(v),len(pdf))
                pdf[:r]+=v[:r]*comb(R+i-1,i)
                v=np.convolve(v,d[1])
            assert np.max(abs(y-np.cumsum(pdf)))<1e-9
    print('Direct convolutions agree with Fourier calculations.')
if __name__=='__main__':
    check()
    finite()
    print('Finite 1888-site nulls checked with rational arithmetic. KL computed at 60 decimal digits.')
