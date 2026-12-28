from interval import *
def spill(n,B):
    assert n%2==0
    counts=[88**n]
    for j in range(1,B-5*n//2+1):
        r=7*(n+1-j)*counts[-1]
        if j>=17:r+=5*(17*(n+1)-j)*counts[j-17]
        d,w=divmod(r,j*88)
        assert w==0
        counts.append(d)
    return 1-F(sum(counts),100**n)
for n,B,u in [(600,2273,1000),(960,3561,1250),(1680,6109,1375),(1680,6800,1375)]:
    p=F(u,50000)
    c=cutoff(n,20,9)
    a,b,j=exact(n,20,9,c)
    assert 20*a<=b
    a,b,j=check(n,20,9,c,p.numerator,p.denominator,largest=False)
    s=spill(n,B)
    v=F(a,b)-s
    assert 5*v>=4
    print(n,c,B,'proxy pp',u/1000,'worst j',j,'budget loss',float(s),'power guaranteed >=',int(10000*v)/10000,flush=True)
