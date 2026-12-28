from theory import *
import itertools
def exhaustive(t):
    m=t+1;M=2*t+4
    from collections import defaultdict
    stats=defaultdict(lambda:[0,0,0])
    for fresh in itertools.product([0,1],repeat=m):
        for end in itertools.product([0,1],repeat=M):
            stat=stats[sum(fresh),sum(end)]
            stat[0]+=1
            j=sum(end[:4])
            if not (fresh[0] and 1<=j<=3):continue
            stat[1]+=1
            lead=1
            for z in range(1,m):
                lead+=fresh[z]-end[2+2*z]*end[3+2*z]
                if lead==0:break
            if lead:stat[2]+=2 if j!=1 else 1
    for (k,h),(n,a,b) in stats.items():
        assert F(a,n)==coeff(t,k,h)[1] and F(b,2*n)==ordered_coeff(t,k,h)
for t in [0,1,2,3,4,8,12,16,24,32]:
    if t<=3:exhaustive(t)
    m=t+1;M=2*t+4
    gaps=[]
    for k in range(m+1):
        for h in range(M+1):
            d,f,v=coeff(t,k,h)
            a=ordered_coeff(t,k,h)
            assert 0<=max(0,d)<=a<=v<=f<=1
            for mode in ['all','thin']:
                s=score(t,k,h,mode)
                x,y,z=quant(s)
                assert min(x,y,z)>=0 and x+y/2==s
            if t:
                l=lower_coeff(t,k,h)
                assert l<=max(0,d) and (f or not l)
            gaps.append(float(a-max(0,d)))
    print(t,'strict cells',sum(g>0 for g in gaps),'/',len(gaps),'max gap',max(gaps))
for n in [120,480,1200]:
    for a,b in [(1,1),(20,9)]:
        c=cutoff(n,a,b)
        u,v,j=exact(n,a,b,c)
        assert u*20<=v and abs(u/v-max(tri_curve(n,a,b,c)))<1.e-11
        assert max(tri_curve(n,a,b,c+1))>.05
        print(n,a,b,c,u/v,j)
