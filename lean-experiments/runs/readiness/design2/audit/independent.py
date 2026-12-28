"""Independent audit. No imports from the original design or fit code."""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from math import comb,log,ceil
import csv,json
D=Path(__file__).resolve().parent.parent
def read(path):
    with open(D/path) as f:return list(csv.DictReader(f))
def save(path,rows):
    with open(Path(__file__).parent/path,'w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
fits=json.loads((D/'../oracle/fits.json').read_text(),parse_float=F)
def population(pts,weights):
    for pt,w in zip(pts,weights,strict=True):
        a,l,h,t,u=pt
        assert t in (0,1) and u in (0,1) and 0<=l<=1 and 0<=h<=1 and 0<=a<=1 and w>=0
        x=0 if t else l
        y=1 if u else h
        q=a*x+(1-a)*y
        if w*a:yield F(w*a,sum(weights)),q,x,t
        if w*(1-a):yield F(w*(1-a),sum(weights)),q,y,u
def pop(label):
    d=fits[label]['mle']
    return list(population(d['pts'],d['weights']))
def gain(law):
    return sum(w*x*max(q-x*x,0) for w,q,x,t in law)
def gateword(bits,coin):
    # Potential failure bits for four endings. Branch on first two in order.
    a,b,c,d=bits
    if a!=b:
        if coin:return 2,True
        if c:return 3,True
        return 4,bool(d)
    if a==0:return 3,bool(c)
    if c==0:return 3,True
    return 4,not d
def checkgate():
    for i in range(5):
        flags=sum(gateword(bits,c)[1] for bits in product(range(2),repeat=4) if sum(bits)==i for c in range(2))
        # Independent Bernstein coefficients conditional on count
        assert F(flags,2*comb(4,i))==[0,F(1,2),1,1,0][i]
    # For the other gates, enumerate three potential endings and a uniform quarter.
    for a in [F(1),F(3,2)]:
        for i in range(4):
            flags=0
            for (f,s,t),c in product(product(range(2),repeat=3),range(4)):
                if f+s+t==i:
                    flags+=int((f!=s and (c<2*a or t)) or (a>1 and f==s==1 and not t))
            assert F(flags,4*comb(3,i))==a*(F(i,3)-int(i==3))
def walks():
    # Sum probability of first returns via Catalan paths with inserted zeros.
    checks=0
    for n in range(1,14):
        for u in range(6):
            for v in range(6-u):
                p,d,s=F(u,5),F(v,5),1-F(u+v,5)
                surv=p-sum(F(comb(2*h,h),h+1)*(p*d)**(h+1)*comb(t-2,2*h)*s**(t-2*h-2)
                     for t in range(2,n+1) for h in range((t-2)//2+1))
                plug=sum(F((i-j)*comb(n,i)*comb(n-i,j),n)*p**i*d**j*s**(n-i-j)
                     for i in range(1,n+1) for j in range(min(i,n-i+1)))
                assert surv==plug and surv>=max(0,p-d)
                checks+=1
                if not p:continue
                # Solve tridiagonal first-step equations by elimination.
                K=n+1
                den=p+d; c=[];rhs=[]
                for j in range(1,K):
                    piv=den-(d*c[-1] if c else 0)
                    c.append(p/piv)
                    rhs.append((1+(d*rhs[-1] if rhs else 0))/piv)
                prob,work=F(1),F(0)
                for b,l in zip(reversed(c),reversed(rhs)):
                    prob,work=b*prob,l+b*work
                r=d/p
                assert prob==1/sum(r**j for j in range(K))
                assert 0<=p*prob-max(0,p-d)<=min(p,d)/K
                assert work*p<=K-1
    print('Exact first-return, ballot and exit checks:',checks)
def limits():
    # Positive-coefficient midpoint proof reduces to these endpoint constants.
    assert F(1,64)*(F(3,16)+F(1,64)) < F(7,2048)
    assert F(1,2)*F(1,4)*16==2
    for e in [2.**(-i) for i in range(6,25)]:
        t=16*e
        import math
        assert -.5*math.log1p(-4*t*t)<=8*t*t/3
    for r in read('holdout.csv'):
        n=int(r['n']);j=int(r['j'])
        prob=F(sum(comb(n,i)*24**(n-i) for i in range(j+1)),25**n)
        assert 20*prob<=1 and abs(float(prob)-float(r['size']))<1e-13
    print('Calibration and constants checked.')
def cells(law,m):
    # Probability for any particular ordered word of i failed endings.
    out={}
    for i in range(m+1):
        for tag,b in product(range(2),repeat=2):
            out[i,tag,b]=sum(w*(q if b else 1-q)*(x**i)*(1-x)**(m-i)
                              for w,q,x,t in law if t==tag)
    assert sum(comb(m,k[0])*v for k,v in out.items())==1
    return out
def lnint(u):
    # Exact rational enclosure via log(u) = 2 atanh((u-1)/(u+1)).
    assert u>0
    if u<1:
        l,h=lnint(1/u);return -h,-l
    if u>2:
        n=0
        while u>2:u/=2;n+=1
        l,h=lnint(u);a,b=lnint(F(2))
        return l+n*a,h+n*b
    # Round arguments outwards before summing.
    z=(u-1)/(u+1)
    S=10**18
    def approx(t):
        return 2*sum(t**i/i for i in range(1,36,2))
    low=F(int(S*z),S);high=low+F(1,S)
    return approx(low),approx(high)+2*high**37/37/(1-high**2)
def divergence():
    threshold=(4*lnint(F(16))[0]+lnint(F(4,19))[0])/5
    assert threshold>F(19064,10000)
    allz=json.loads((D/'shallow.json').read_text(),parse_float=F)
    rows=[]
    for r in read('bounds.csv'):
        name=r['world'];m=int(r['endings'])
        z=allz[name+'_'+str(m)]
        n=list(map(int,r['multiplicities'].split()))
        assert sum(n)==1888
        R=list(population(z['pts'],n))
        assert gain(R)>F(1,50)
        p,q=cells(pop(name),m),cells(R,m)
        kl=sum(comb(m,k[0])*p[k]*lnint(p[k]/q[k])[1] for k in p if p[k])
        assert kl<=F(r['upper'])
        starts=threshold/kl
        assert ceil(starts)>=int(r['min_blocks'])
        rows.append(dict(name=name,m=m,gain=float(gain(R)),upper_KL=float(kl),mean_start_floor=float(starts),
                         integer_max_starts_at_least=ceil(starts),hard_budget_min=ceil(starts)*(m+3)/2))
    save('kl.csv',rows)
    print('All eight KL bounds verified with rational enclosures.')
if __name__=='__main__':
    checkgate();walks();limits();divergence()
