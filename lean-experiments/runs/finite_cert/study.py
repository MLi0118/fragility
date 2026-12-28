"""Finite synthetic diagnostic. No generation models or external data."""
import os
for key in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:
    os.environ[key]='1'
import csv
from itertools import product
from math import comb, ceil
from pathlib import Path
from fractions import Fraction as F
import sys
import numpy as np
from scipy.optimize import minimize
from scipy.stats import beta,binom
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from sparse_moment_bounds import bernstein_rows, DESIGNS, upper_bound
OUT=Path(__file__).resolve().parent
ALPHA=.05
DELTA=.02
REPS=500
SEED=79193
SIZES=(200,400,1000)
rng=np.random.default_rng(SEED)

def save(name, rows):
    with (OUT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

# (weight of theorem type, support of prefix failure rates, unconditional prefix weights)
def failed(q,xs,p):
    weights=np.array(p)*q/np.array(xs)
    return (1.,np.array([*xs,0.]),np.r_[weights,max(0,1-weights.sum())])
def mix(*terms):
    return [(outer*w,xs,p) for outer,types in terms for w,xs,p in types]
def rare(a):
    return mix(*[(.5,[failed(q,[a],[1])]) for q in (.2,.8)])
def special(fraction):
    # difficult rare subgroup: q=.75; a promising prefix occurs on 1/3 of the original draws.
    return mix((fraction,[(1.,np.array([.25,1]),np.array([1/3,2/3]))]),(1-fraction,[(1.,np.array([1.,0.]),np.array([.5,.5]))]))
scenarios={
    'zero':rare(1.),
    'rare':rare(.995),
    'moderate':rare(.985),
    'frequent':rare(.96),
    'flat': [failed(.5,[.75],[1])],
    'A':[failed(9/16,[.75,1],[.8,.2])],
    'B':[failed(9/16,[2/3,7/8],[.36,.64])],
    'small_gain':special(.15),
    'boundary':special(.02*192/11),
    'unsafe':special(.65),
}
def latent(pop):
    assert np.isclose(sum(t[0] for t in pop),1)
    for w,xs,p in pop:
        assert np.isclose(sum(p),1) and min(p)>=0
        q=xs@p
        for x,v in zip(xs,p):
            yield w*v,q,x
def moments(pop):
    return {key:sum(w*np.prod([p@(xs**int(j)) for j in key]) for w,xs,p in pop)
            for key in DESIGNS['all4']}
def pmf(pop):
    # bits are original failure, restart failure, first and second suffix failures
    return np.array([sum(w*np.prod([a if b else 1-a for a,b in zip((x,q,x,x),obs)])
            for w,q,x in latent(pop)) for obs in bits])
bits=np.array(list(product((0,1),repeat=4)))
f,r,s,t=bits.T
w3=f*r*(1-s)
w4=f*r*(1-s*t)
mix3=r*(f!=s)
mix4=r*((f+s+t>0)&(f+s+t<3))
# Tokens in full-generation equivalents. For the symmetric methods run the
# independent fresh path first and simulate the whole sibling block only on a miss.
costs={'stage3':1+f+.5*f*r,'stage4':1+f+.5*f*r*(1+s),
       'sym3':1+1.5*r,'sym4':1+r*(1.5+.5*(f==s))}
inds={'1':f,'11':f*r,'2':f*s,'21':f*r*s,'3':f*s*t,'31':f*r*s*t}
def cp(n,tail):
    a=np.arange(n+1)
    return np.r_[0.,beta.ppf(tail,a[1:],n-a[1:]+1)],np.r_[beta.isf(tail,a[:-1]+1,n-a[:-1]),1.]
def summary(name,n,method,u,gain,cost,exact=''):
    return dict(case=name,N=n,method=method,truth_pp=100*gain,
        mean_full_cost=cost,median_pp=100*np.median(u),p10_pp=100*np.quantile(u,.1),
        p90_pp=100*np.quantile(u,.9),coverage=np.mean(u>=gain-1e-12),
        **{'pass_'+str(i)+'pp':np.mean(u<=i/100) for i in (1,2,3,5)},power_exact=exact)
def transforms(u):
    p=np.minimum(u,.25)
    return p-4*p**3
methods={
    'stage3':(w3,lambda u: u*(2-u)),
    'stage4':(w4,lambda u:u),
    'cubic4':(w4,transforms),
    'sym3':(mix3,lambda u:u*(1-u/4)),
    'sym4':(mix4,lambda u:transforms(2*u/3))}
# An exchangeable sibling block of size h has at least one pass and miss with probability C.
# e1=P(R fails, original fails, suffix passes)=C/2 for h=2.
# pi=P(R fails, original fails, any suffix passes)<=2C/3 for h=3.
def transcript_matrix(m):
    # integer coefficients of P(R, sum of the three sibling misses) in the moments
    one,q,q2,x2,qx2,x3,qx3=m.T
    full=[one,q,x2,x3]
    part=[q,q2,qx2,qx3]
    def cell(z,j):
        return comb(3,j)*sum((-1)**i*comb(3-j,i)*z[j+i] for i in range(4-j))
    return np.array([cell(full,j)-cell(part,j) for j in range(4)]+
                    [cell(part,j) for j in range(4)]).T

def bet():
    # Train one test on a fixed, independent analytic population; no evaluation lookup.
    # Optimize E_alt log b subject to E[b]+lambda*(G-delta)<=1 for all types.
    train=0.98*pmf(rare(.99))+0.02/16
    idx=4*r+f+s+t
    prior=np.bincount(idx,weights=train,minlength=8)
    rows=np.array(list(bernstein_rows(DESIGNS['four'],24)),dtype=np.int64)
    scale=int(rows[0,0])
    cells=transcript_matrix(rows[:,:-1])
    assert np.all(cells.sum(1)==scale)
    mat=np.column_stack([cells/scale,rows[:,-1]/scale-DELTA])
    def obj(z):return -prior@np.log(z[:8])
    def grad(z):return np.r_[-prior/z[:8],0.]
    active=set()
    z=np.r_[np.ones(8),0.]
    for _ in range(80):
        vals=mat@z
        active.update(np.argsort(vals)[-12:])
        A=mat[sorted(active)]
        result=minimize(obj,z,jac=grad,method='SLSQP',bounds=[(.00001,5)]*8+[(0,120)],
            constraints=[dict(type='ineq',fun=lambda x:1-A@x,jac=lambda x:-A)],
            options={'maxiter':300,'ftol':1.e-12})
        z=result.x
        if (mat@z).max()<1+1e-9:break
    # Verify normalization exactly over Bernstein coefficients after quantization.
    # Divide b and lambda by an upper bound on the maximum left hand side.
    nums=[round(v*10**8) for v in z]
    assert min(nums)>0
    maxnum=max(sum(int(c)*a*50 for c,a in zip(row,nums))+
               nums[-1]*(int(g)*50-scale) for row,g in zip(cells,rows[:,-1]))
    factor=F(scale*50,maxnum)
    values=[float(factor*v) for v in nums]
    weights=np.array(values[:8]); lam=values[8]
    print("frozen bet",weights,lam)
    assert (mat@np.array(values)).max()<=1+1.e-10
    save('bet.csv',[dict(cell=i,numerator=v,common_factor=str(factor),value=values[i]) for i,v in enumerate(nums)])
    return weights[idx],lam


def shape_counts(shape,pop,n):
    labels=np.repeat(range(len(shape)),list(map(int,shape)))
    allbits=bits[:,:len(labels)] if len(labels)==4 else np.array(list(product((0,1),repeat=len(labels))))
    probs=np.zeros(len(allbits))
    for w,x,p in pop:
        a=np.full(len(allbits),w)
        for j,h in enumerate(map(int,shape)):
            k=allbits[:,labels==j].sum(1)[:,None]
            a*=((x**k*(1-x)**(h-k))@p)
        probs+=a
    assert np.isclose(probs.sum(),1)
    counts=rng.multinomial(n,probs,size=REPS)
    used={}
    for sub in product((0,1),repeat=len(labels)):
        if not sum(sub):continue
        code=''.join(map(str,sorted([c for c in np.bincount(labels[np.array(sub,bool)]) if c],reverse=True)))
        if code not in used:used[code]=counts@np.prod(allbits[:,np.array(sub,bool)],axis=1)
    return used

def boxes(design,pop,counts,n):
    keys=DESIGNS[design]
    ns={k:0 for k in keys}
    data={k:np.zeros(REPS,dtype=int) for k in keys}
    if design in ('four','three'):
        for k in keys:
            data[k]=counts@inds[k]
            ns[k]=n
    else:
        shapes=[k for k in keys if sum(map(int,k))==int(design[-1])]
        for j,shape in enumerate(shapes):
            size=n//len(shapes)+int(j<n%len(shapes))
            for k,x in shape_counts(shape,pop,size).items():
                ns[k]+=size
                data[k]+=x
    lo,hi=[],[]
    for key in keys:
        l,u=cp(ns[key],ALPHA/(2*len(keys)))
        lo.append(l[data[key]])
        hi.append(u[data[key]])
    return np.array(lo).T,np.array(hi).T

def box_check(name,n,design,pop,counts,gain,solves):
    # A feasible population in the simultaneous box supplies a LOWER bound on
    # the sharp upper endpoint. Avoid thousands of redundant LPs.
    keys=DESIGNS[design]
    lo,hi=boxes(design,pop,counts,n)
    vals=np.array([moments(pop)[k] for k in keys])
    good=((lo<vals+1e-13)&(hi>vals-1e-13)).all(1)
    lower=np.zeros(REPS)
    for x in (.2,.4,.5,.6,2/3,.8,.9):
        hard=np.array([x**sum(map(int,k)) for k in keys])
        # Move along line segment to a constant X=Q=x population
        direction=hard-vals
        with np.errstate(divide='ignore',invalid='ignore'):
            top=np.where(direction>1e-14,(hi-vals)/direction,
                         np.where(direction< -1e-14,(lo-vals)/direction,1.))
        p=np.maximum(0.,np.minimum(1.,top.min(1))-1e-10)
        lower=np.maximum(lower,np.where(good,(1-p)*gain+p*x*x*(1-x),0))
    if design in ('three','four') and n==1000 and name in ('rare','moderate','flat','A'):
        # Run the actual degree-8 upper relaxation only on a small subset.
        for j in range(6):
            intervals={k:(F(max(0,int(np.floor(lo[j,i]*1e10))-1),10**10),
                          F(min(10**10,int(np.ceil(hi[j,i]*1e10))+1),10**10)) for i,k in enumerate(keys)}
            bound=float(upper_bound(intervals,degree=8)[0])
            assert bound>=lower[j]-1.e-8
            solves.append(dict(case=name,N=n,design=design,rep=j,lower_pp=100*lower[j],upper_pp=100*bound))
    return dict(case=name,N=n,design=design,truth_in_box=good.mean(),
                median_floor_pp=np.median(lower)*100,
                blocked2=np.mean(lower>.02+1.e-10),blocked5=np.mean(lower>.05+1.e-10))

def main():
    weights,lam=bet()
    assert np.allclose(pmf(scenarios['A']),pmf(scenarios['B']))
    results=[];checks=[];truth=[];solves=[]
    for name,pop in scenarios.items():
        probs=pmf(pop)
        assert np.isclose(probs.sum(),1.)
        gain=sum(w*x*max(0.,q-x**2) for w,q,x in latent(pop))
        assert gain<=probs@w4+1e-12
        if name=='boundary':assert abs(gain-.02)<1e-12
        truth.append(dict(case=name,gain_pp=gain*100,exclusive_pp=100*(probs@w4),
                          first_probe_pp=100*(probs@w3),
                          sym4_event_pp=100*(probs@mix4),
                          bet_mean_bound_pp=100*(DELTA+(1-probs@weights)/lam)))
        for n in SIZES:
            counts=rng.multinomial(n,probs,size=REPS)
            _,U=cp(n,ALPHA)
            for method,(obs,transform) in methods.items():
                bound=transform(U)
                k=np.sum(bound<=DELTA)-1
                event=float(probs@obs)
                exact=binom.cdf(k,n,event)
                cost=probs@costs[method if method!='cubic4' else 'stage4']
                u=bound[counts@obs]
                assert transform(event)+1e-10>=gain and np.all(np.diff(bound)>=-1.e-12)
                results.append(summary(name,n,method,u,gain,cost,exact))
            log_e=counts@np.log(weights)
            u=DELTA+(1-np.exp((log_e-np.log(1/ALPHA))/n))/lam
            results.append(summary(name,n,'bet4',np.clip(u,0,1),gain,3.))
            for design in ('three','four','all3','all4'):
                checks.append(box_check(name,n,design,pop,counts,gain,solves))
    save('results.csv',results);save('populations.csv',truth)
    save('boxes.csv',checks);save('box_lp.csv',solves)
    print("All checks passed.")
if __name__=='__main__':main()

