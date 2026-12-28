"""Conditional matching diagnostics at common depth and in the disjoint extension."""
from analyze import *
def test(m,extra):
    n,prior,cases=load(m)
    rng=np.random.default_rng(17492)
    pm=np.ones(1); observed=0
    equal=0;null=np.zeros(20000)
    groups=0
    for i,v in cases.items():
        ls=v[16:] if extra else v[:16]
        t=len(ls)
        if t==0:continue
        groups+=1
        y=np.array([triple(c)[1:] for c in ls])
        assert y.min()>=0
        h=int(y.sum())
        observed+=int(y.prod(1).sum())
        a=np.array([math.comb(t,b)*math.comb(t-b,h-2*b)*2**(h-2*b)/math.comb(2*t,h) if 0<=h-2*b<=t-b else 0 for b in range(t+1)])
        pm=np.convolve(pm,a)
        d={}
        tok=[tuple(c['ends'][a]) for c in ls for a in 'ST']
        ids=np.array([d.setdefault(z,len(d)) for z in tok])
        pairs=ids[rng.random((len(null),len(ids))).argsort(axis=1)]
        pairs[0]=ids
        null+=(pairs[:,::2]==pairs[:,1::2]).sum(1)
    assert np.isclose(pm.sum(),1)
    b=np.arange(len(pm));mean=pm@b
    diff=abs(observed-mean)
    return dict(model=m,scope='extra' if extra else 'primary',prefixes=groups,comparisons=len(pm)-1,both_failed=observed,
                expected=mean,p_exact=pm[abs(b-mean)>=diff-1e-9].sum(),
                identical=int(null[0]),expected_identical=null.mean(),p_identical=np.mean(abs(null-null.mean())>=abs(null[0]-null.mean())-1e-9))
if __name__=='__main__':
    rows=[test(m,e) for m in ['goedel','deepseek'] for e in [False,True]]
    save(D/'pairing.csv',rows)
    for r in rows:print(r)
