"""Outcome-level checks for equal fresh sampling laws and cut eligibility."""
from analyze import *

data=list(csv.DictReader((out/'theorems.csv').open()))
rows=[]
for m,t in product(plan['models'],cuts):
    selected=[r for r in data if r['model']==m and int(r['cut'])==t]
    assert len({r['pid'] for r in selected})==len(selected)==50
    a=sum(r['a']>r['b'] for r in selected)
    b=sum(r['b']>r['a'] for r in selected)
    e=sum(int(r['eligible']) for r in selected)
    z=binomtest(e,len(selected)).proportion_ci(method='wilson')
    rows.append(dict(model=m,cut=t,eligible=e,eligible_fraction=e/len(selected),
         wilson_lower=z.low,wilson_upper=z.high,censored_originals=sum(r['A_status']=='censored' for r in selected),
         original_only=a,reference_only=b,paired_p=binomtest(a,a+b).pvalue if a+b else 1))
write('fresh.csv',rows)

# Use all reserved coordinates, independent of stopping or success.
# A stream's first 128 entries are available at each cut and for both fresh roles at zero.
result=[]
for m,t in product(plan['models'],(0,*cuts)):
    block=plan['seeds'][m]
    arms='ABST' if t else 'AB'
    matrix=np.array([np.concatenate([np.random.Generator(np.random.PCG64(row[arm+str(t)])).random(128)
                for row in block.values()]) for arm in arms])
    for i,x in enumerate(arms):
        for j,y in enumerate(arms[:i]):
            u,v=matrix[i],matrix[j]
            assert len(u)==len(v)==6400 and not np.array_equal(u,v)
            r=pearsonr(u,v)
            result.append(dict(model=m,cut=t,arm1=x,arm2=y,n=len(u),pearson=r.statistic,
                         unadjusted_p=r.pvalue,matches=int(np.sum(u==v))))
write('streams.csv',result)
