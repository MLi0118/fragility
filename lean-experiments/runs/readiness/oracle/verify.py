"""Audit saved bounds without refitting or calling a model."""
from allmarks import exact
from certificate import *
from collections import Counter
def ambiguity(b):
    t=2*b-1
    e=1-b
    aa=[(1-e/b-t*b,[(1,F(0))]),(e/b,[(b,b),(e,F(0))]),(t*b,[(1,F(1))])]
    bb=[(1-t,[(e,b),(b,F(0))]),(t,[(e,b),(b,F(1))])]
    def stats(table):
        m=[F(0)]*8
        for wt,atoms0 in table:
            assert wt>=0
            q=sum(x*y for x,y in atoms0)
            for w,x in atoms0:
                m=[prev+wt*w*term for prev,term in zip(m,[x,x*x,x**3,q*x*(1-x),q*x*x*(1-x),q*q,x*max(0,q-x*x),q*x*(1-x*x)])]
        return m
    a,c=stats(aa),stats(bb)
    assert a[:5]==c[:5] and a[6]==0 and c[6]==2*t*b*b*e**2
    assert a[5]-c[5]==b*e**2*t and a[7]==c[7]==e*b**3*(1-b*b)
    return a,c
def fixed():
    for s,rs in json.loads((D/'dual.json').read_text()):
        options=tables(s['model'])[1]
        weights=list(map(F,s['weights'].split(',')))
        assert {sum(c)-sum(c[4:6]) for c in options}=={v['n'] for v in rs}
        for r in rs:
            n=r['n'];aw=F(r['AW'])
            assert aw==min(F(s['alpha'])*prod(w**int(k) for w,k in zip(weights,c) if w) for c in options if sum(c)-sum(c[4:6])==n)
            a,b=tangent(n,aw,F(r['h']))
            k=F(r['k']);scale=10**10
            d=[k*w for w in weights]+[F(1)]
            d[4]=d[5]=k*b
            assert all(F(i,scale)>=v for i,v in zip(r['dual'],d))
            assert verify(r['dual'],r['top'])[0] and F(r['top'],scale)-k*a==F(r['exact'])
        assert float(max(F(v['exact']) for v in rs))==s['upper']
    print('All 10 projected bounds including all possible unknown completions verified.')
def empirical():
    fits=json.loads((D/'fits.json').read_text())
    finite=json.loads((D/'finite.json').read_text())
    options={m+'-'+str(j+1):c for m in ('goedel','deepseek') for j,c in enumerate(tables(m)[1])}
    records=list(csv.DictReader((D/'allmarks.csv').open()))
    assert len(records)==len(options)==len(finite)==27
    for row in records:
        tag=row['label'];c=options[tag]
        assert list(c)==fits[tag]['mle']['c']
        a,x,b,y=map(float,row['atoms'].split())
        g,p=exact(c,list(map(int,row['counts'].split())),[[a,x,1,0,1],[a,x,1,0,0],[b,0,y,1,0],[b,0,y,0,0]])
        assert g>F(1,50) and p>F(1,20)
        for lab in ['high','low']:
            v=finite[tag][lab]
            assert sum(v['nums'])==1888
            if lab=='low':
                assert all(F(str(a))+F(str(x))>=1 and u==0 for a,u,x,l,r in v['pts'])
            m=np.array(v['nums'])@law(np.array(v['pts']))/1888
            assert m[-1]>=.02 if lab=='high' else abs(m[-1])<1e-12
        for k in ['mle','null_dual']:
            fit=fits[tag][k];m=np.array(fit['m']);d=np.array(fit['dual'])
            assert np.max(np.abs(m-np.array(fit['weights'])@law(np.array(fit['pts']))))<1.e-11
            assert np.max(np.abs(m[:9]*d[:9]-np.array(c)/sum(c)))<1.e-11
            assert enclosure(d,1+fit['t']*m[-1],4e-7)[0]<=fit['dual_cap']+1e-13
    print('All 27 finite-population all-mark obstructions verified with rational arithmetic. Likelihood fits and supports checked.')
if __name__=='__main__':
    for j in range(2,65):a,c=ambiguity(1-F(1,j))
    a,c=ambiguity(F(5,6))
    print('Identical pooled transcript example: pi',float(c[7]),'G',float(a[6]),float(c[6]),'1888-site G',float(c[6]*1845/1888))
    fixed();empirical()
