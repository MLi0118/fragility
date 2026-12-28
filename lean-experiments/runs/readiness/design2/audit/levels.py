"""Moment checks for the signed multilevel construction.
Forward finite-state calculation with holds, with an independent spectral check."""
from independent import *
import numpy as np
from scipy.special import comb as binomcoeff
def conditional(x,q,k):
    p,d=q*(1-x*x),(1-q)*x*x
    if k==1:return 2*x*p,0.
    u=np.zeros(k-1)
    u[0]=2*x*p
    cleared=0.;work=0.
    for i in range(k*k-1):
        work+=u.sum()
        cleared+=d*u[0]
        y=(1-p-d)*u
        y[1:]+=p*u[:-1];y[:-1]+=d*u[1:]
        u=y
    if p*d>0:
        angles=np.arange(1,k)*np.pi/k
        r=1-p-d+2*np.sqrt(p*d)*np.cos(angles)
        # Probability of absorption at 0 by L uses (1,1) of the killed matrix powers.
        check=4*x*p*d/k*np.sum(np.sin(angles)**2*(1-r**(k*k-1))/(1-r))
        assert abs(cleared-check)<1e-10
    assert work<=2*x*(k-1)+1e-10
    return 2*x*p-cleared,work
def calculate(b):
    law=[((1-b)/2,.25,0.,0),(b,.25,.25,0),((1-b)/2,.25,.5,0)]
    g=float(gain(law))
    prev=0.
    rows=[]
    for l in range(8):
        k=2**l
        H,work=np.sum([w*np.array(conditional(x,q,k)) for w,q,x,t in law],axis=0)
        correction=abs(H-prev)
        assert l==0 or H<=prev+1e-12
        assert -1e-11<=H/2-g<=(.25+1/(2*np.sqrt(2)))/k+1e-11
        assert correction*k/4<=1
        rows.append(dict(b=b,G=g,K=k,L=k*k-1,excess=H/2-g,mean_rounds=work,
                         level_second_moment=correction/4,cost_variance_upper_product=(3.5+2*work)*correction/4))
        prev=H
    return rows
if __name__=='__main__':
    rows=calculate(0)+calculate(64*.01/3)+calculate(64*.02/3)
    save('levels.csv',rows)
    print('Three workloads and eight coupled levels passed. Largest product of cost and second-moment bounds',
          max(r['cost_variance_upper_product'] for r in rows))
