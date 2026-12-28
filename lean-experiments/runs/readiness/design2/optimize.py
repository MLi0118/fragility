"""Size-calibrated serial design search and joint cost/power calculations."""
from walk import *
from functools import lru_cache
from scipy.stats import nbinom
from scipy.fft import rfft,irfft,next_fast_len
import csv
def save(name,rows):
    with (D/name).open('w',newline='') as f:
        t=csv.DictWriter(f,fieldnames=rows[0]);t.writeheader();t.writerows(rows)
BUDGETS=[1000,1650,2000,2500,3000,4000]
@lru_cache(None)
def plans(m,maxB):
    p=.01*m
    k=np.arange(0,int(maxB*p)+12)
    n=nbinom.ppf(.95,k+1,p).astype(int)+k+1
    assert np.all(binom.cdf(k,n,p)<=.05) and np.all(binom.cdf(k,n-1,p)>.05)
    return [(int(i),int(j)) for i,j in zip(n,k) if 3*(i-j)<=maxB*2]
def cdf(d,n,k):
    # Neg. binomial stopping, alias tail <= exp(-30) from the unconditional
    # N-trial cost Chernoff bound. Use full degree if smaller.
    charges=np.arange(d.shape[1])
    t=np.geomspace(.0003, min(.15,500/charges[-1]),25)
    cutoff=np.min((30+n*np.log(np.exp(np.outer(t,charges))@d.sum(axis=0)))/t)
    M=next_fast_len(max(d.shape[1],min(int(cutoff)+2,1+n*charges[-1])),real=True)
    a,b=rfft(d,n=M)
    u=n-k
    # Horner sum of the truncated negative binomial
    s=1.
    for j in range(k,0,-1):s=1.+s*b*((u+j-1)/j)
    pdf=irfft((a**u)*s,n=M)
    assert pdf.min()>-1.e-9
    y=np.cumsum(pdf)
    assert abs(y[-1]-binom.cdf(k,n,d[1].sum()))<1.e-8
    return np.clip(np.maximum.accumulate(y),0,1)
def power(d,n,k,b):
    y=cdf(d,n,k)
    return float(y[min(int(b*2),len(y)-1)])
def design(z,m,k,L):
    d=dist(z,m,k,L)
    h=d[1].sum()
    row=dict(m=m,K=k,L=L,G=base(z)[0],pi=base(z)[1],proxy=h*2/m,mean=cost(d))
    opts=plans(m,max(BUDGETS))
    best=np.zeros(len(BUDGETS))-1
    choice=np.zeros((len(BUDGETS),2),int)
    least=np.inf;at=(0,0)
    for n,j in opts:
        easy=binom.cdf(j,n,h)
        feasible=3*(n-j)<=np.multiply(2,BUDGETS)
        if np.all((best>=easy)|~feasible) and (easy<.8 or 3*(n-j)>=least*2):continue
        y=cdf(d,n,j)
        p=y[np.minimum(len(y)-1,np.multiply(2,BUDGETS))]
        bigger=(p>best)&feasible
        choice[bigger]=[n,j];best[bigger]=p[bigger]
        if y[-1]>=.8:
            b=np.searchsorted(y,.8)/2
            if b<=max(BUDGETS) and b<least:
                least=b;at=(n,j)
    row.update(B80=least,N80=at[0],k80=at[1])
    for b,p,(n,j) in zip(BUDGETS,best,choice):
        row.update({f'p{b}':p,f'n{b}':n,f'j{b}':j})
    return row
def menu():
    for m in [2,3,4]:
        yield m,1,0
        for k in [2,3,4,5,7]:
            for L in [4,8,12,16,24,32,48,64,96,128,192]:
                if k<=L+1:yield m,k,L
def search(label):
    z=load(label)
    rows=[dict(label=label,**design(z,*t)) for t in menu()]
    save(label+'.csv',rows)
    for m in (2,3,4):
        r=[x for x in rows if x['m']==m]
        for b in ('B80',1650,2500):
            y=min(r,key=lambda x:x['B80'] if type(b)==str else -x[f'p{b}'])
            print(b,{k:round(float(y[k]),6) for k in ['m','K','L','proxy','mean','B80','N80','k80','p1650','n1650','j1650','p2500','p3000']},flush=True)
if __name__=='__main__':
    import sys
    search(sys.argv[1])
