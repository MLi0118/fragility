"""Exact distribution of identical pairs under random pairing given multiset of endings."""
from analyze import *
from fractions import Fraction as F
from math import comb,factorial
def pmf_equal(labels):
    n=len(labels)
    counts=np.array([1],dtype=object)
    for c in Counter(labels).values():
        choices=[comb(c,2*i)*factorial(2*i)//(2**i*factorial(i)) for i in range(c//2+1)]
        counts=np.convolve(counts,np.array(choices,dtype=object))
    mass=np.full(len(counts),F(0),dtype=object)
    den=1
    for i,ways in enumerate(counts):
        if i:den*=n-2*i+1
        for j in range(i+1):
            mass[j]+=F(ways*(-1)**(i-j)*comb(i,j),den)
    assert min(mass)>=0 and sum(mass)==1
    return mass
def summarize(m):
    _,_,cases=load(m)
    out=[]
    for region in ['first','extra','all']:
        pm=np.array([F(1)],dtype=object)
        obs=0;corr=[]
        for i,v in cases.items():
            ls={'first':v[:16],'extra':v[16:],'all':v}[region]
            if not ls:continue
            labels=[tuple(c['ends'][a]) for c in ls for a in 'ST']
            p=pmf_equal(labels)
            matches=sum(x==y for x,y in zip(labels[::2],labels[1::2]))
            if region=='extra':print(m,i,len(ls),matches,float(sum(j*w for j,w in enumerate(p))))
            pm=np.convolve(pm,p)
            obs+=matches
            for c in ls:
                uniforms=[np.random.Generator(np.random.PCG64(c['streams'][a][0]['seed'])).random(128) for a in 'ST']
                assert not np.any(uniforms[0]==uniforms[1])
                corr.append(uniforms)
        mean=sum(j*w for j,w in enumerate(pm))
        pval=sum(w for j,w in enumerate(pm) if abs(j-mean)>=abs(obs-mean))
        r,p=pearsonr(*np.array(corr).transpose(1,0,2).reshape(2,-1))
        out.append(dict(model=m,scope=region,observed=obs,expected=float(mean),p_exact=float(pval),r=r,p_uniform=p))
    return out
if __name__=='__main__':
    save(D/'collision.csv',summarize('goedel')+summarize('deepseek'))
