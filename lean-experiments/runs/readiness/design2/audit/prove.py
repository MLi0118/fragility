"""Integer lower bound on queue power and finite-depth upper bounds."""
from independent import *
from collections import defaultdict
import numpy as np
S=1<<31
def old(law):
    # Independent reconstruction of the nine pooled cells of the old audit.
    out=[F(0)]*9
    for w,q,x,t in law:
        if t:
            assert x==0 or x==1
            out[7+int(x)]+=w
            continue
        for f,s,v,b,k in product(range(2),range(2),range(2),range(2),range(4)):
            m=f+s+v
            weight=w*x**m*(1-x)**(3-m)*(q if b else 1-q)/4
            if f+s==0:i=0
            elif f+s==2:i=1 if v else (5 if b else 3)
            elif not b:i=2
            elif k<3:i=4
            else:i=5 if v else 6
            out[i]+=weight
    assert sum(out)==1
    return out
def hit(law,n):
    # Strict survival conditional on t actual discordances in n comparisons.
    # Ballot on the +/- steps. Use unconditional trinomial words.
    h=F(0)
    for w,q,x,_ in law:
        p=q*(1-x**2);d=(1-q)*x**2
        h+=2*w*x*sum(F(i-j,n)*comb(n,i)*comb(n-i,j)*p**i*d**j*(1-p-d)**(n-i-j)
                       for i in range(1,n+1) for j in range(min(i,n-i+1)))
    return h
def gate_and_walk(law):
    # Estimate the joint law from below by flooring nonnegative flows.
    # No mass is rescaled upwards.
    J=10**22
    mass=[[0]*136 for _ in range(2)]
    for w,q,x,_ in law:
        active=defaultdict(int)
        for bits in product(range(2),repeat=4):
            i=sum(bits)
            prob=w*x**i*(1-x)**(4-i)/2
            for coin in (0,1):
                k,test=gateword(bits,coin)
                c=k+1+2*test
                flag=q*test
                mass[0][c]+=int(J*prob*(1-flag))
                active[1,c]+=int(J*prob*flag)
        trans=[]
        for f,s,t in product(range(2),repeat=3):
            v=(q if f else 1-q)*x**(s+t)*(1-x)**(2-s-t)
            trans.append((f-s*t,3+s,v.numerator,v.denominator))
        for depth in range(1,33):
            nxt=defaultdict(int)
            for (lead,c),amt in active.items():
                for up,extra,num,den in trans:
                    add=amt*num//den
                    if lead+up==0:mass[0][c+extra]+=add
                    elif lead+up==4 or depth==32:mass[1][c+extra]+=add
                    else:nxt[lead+up,c+extra]+=add
            active=nxt
    assert sum(map(sum,mass))<=J
    return [np.array([v*S//J for v in row[4:]],dtype=np.int64) for row in mass]
def lower(law):
    a,b=gate_and_walk(law)
    # Every m=4 gate uses at least four half-units. Subtract for all N.
    assert a.sum()+b.sum()<=S
    size=3300-4*544+1
    # Cell values are floor(probability * 2^31). Convolution inputs have
    # nonnegative total <= S, so each accumulated entry fits in int64.
    d=np.zeros((15,size),np.int64)
    d[0,0]=S
    for i in range(544):
        for j in range(min(14,i+1),-1,-1):
            z=np.convolve(d[j],a)[:size]
            if j:z+=np.convolve(d[j-1],b)[:size]
            d[j]=z//S
        assert d.min()>=0 and d.sum()<=S
    return F(int(d.sum()),S)
def binupper(h):
    p=int(h*10**10);q=10**10-p
    return F(sum(comb(544,k)*p**k*q**(544-k) for k in range(15)),10**5440)
def klupper(p,q):
    return sum(i*lnint(i/j)[1] for i,j in zip(p,q) if i)
if __name__=='__main__':
    tables=json.loads(Path('pair.json').read_text(),parse_float=F)
    laws={}
    for k,v in tables.items():
        assert sum(v['counts'])==1888
        laws[k]=list(population(v['pts'],v['counts']))
    P=laws['P'];g=gain(P);pi=hit(P,1)/2
    power=lower(P)
    print('P lower power',power,float(power),flush=True)
    assert power>F(806,1000)
    r=read('bounds.csv')[0]
    z=json.loads((D/'shallow.json').read_text(),parse_float=F)['goedel-0_3']
    R=list(population(z['pts'],list(map(int,r['multiplicities'].split()))))
    assert gain(R)>F(1,50)
    p,q=cells(P,3),cells(R,3)
    kl=sum(comb(3,k[0])*p[k]*lnint(p[k]/q[k])[1] for k in p if p[k])
    print('P finite full 3+1 KL upper',float(kl),'minimum complete blocks',ceil(F(19064,10000)/kl))
    for k,V in laws.items():
        h=hit(V,33)
        assert abs(gain(V)-g)<F(1,10**9) and abs(hit(V,1)/2-pi)<F(1,10**9)
        q=old(V); p=old(P)
        assert sum(q[4:6])==F(3,4)*hit(V,1)
        kl=klupper(p,q)
        tv2=kl*17/(3*pi)
        c=fits['goedel-0']['mle']['c']
        prod=F(1)
        for i,j,n in zip(p,q,c):prod*=(j/i)**n
        hcap=binupper(h)
        print(k,'G',float(gain(V)),'pi',float(hit(V,1)/2),'H',float(h),'power upper',float(hcap),
              'KL upper',float(kl),'TV upper',float(tv2)**.5,'likelihood relative to P',float(prod))
        if k=='0.025':assert tv2<F(32,1000)**2 and hcap<F(475,1000)
        if k=='0.1':assert tv2<F(132,1000)**2 and hcap<F(145,1000)
