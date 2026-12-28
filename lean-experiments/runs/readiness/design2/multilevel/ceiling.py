"""Relaxed power ceiling at permanent-flag probability, with boundary randomization."""
from engine import *
rows=[]
for r in csv.DictReader(open('comparison.csv')):
    n=int(r['n_multi'])
    g=gain(r['name'])
    j=int(binom.ppf(.05,n,.04))
    f=(.05-binom.cdf(j-1,n,.04))/binom.pmf(j,n,.04)
    bound=binom.cdf(j-1,n,2*g)+f*binom.pmf(j,n,2*g)
    rows.append(dict(plan=r['plan'],name=r['name'],B=r['B'],n=n,permanent=2*g,j=j,f=f,upper=bound,sim=float(r['multi'])))
save('ceiling.csv',rows)
