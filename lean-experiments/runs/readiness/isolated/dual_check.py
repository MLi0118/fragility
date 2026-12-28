"""Audit the frozen LP by hypergeometric conditioning and weak duality over integers."""
from protocol import *
import numpy as np
import math
from math import comb
from scipy.optimize import linprog
from independent import check_table
def weights():
    import shape as sh
    return (.4*sh.planning(sh.hist('external'))+.4*sh.planning(sh.hist('goedel'))+.2/2100)*sh.V
def run(rebuild=False):
    check_table()
    s=T['wide']['scale'];assert s==10**8 and T['wide']['degree']==[36,20,36]
    y=np.array(T['wide']['scores'],object).reshape(10,21,10)
    assert all(type(z)==int and 0<=z<=s for z in y.flat)
    path=D/'dual.json'
    if rebuild:
        obj=weights()
        d=dict(obj=[float(x).as_integer_ratio() for x in obj.flat],lam=[])
    else:d=read(path)
    # Objective is the exact stored dyadic vector times 22/25 or 28/25.
    step=max(v for u,v in d['obj'])
    wt=np.array([u*(step//v) for u,v in d['obj']],object).reshape(y.shape)
    assert all(step%v==0 and u>=0 for u,v in d['obj'])
    assert np.max(np.abs(np.array(wt/step,float)-weights()))<1e-15
    C=comb(20,4);V=81*C;L=10**14
    den=comb(36,9)
    lift=np.array([[comb(K,k)*comb(36-K,9-k) for k in range(10)] for K in range(37)],object)
    assert (lift.sum(1)==den).all()
    mat=np.kron(lift,lift);m=den**2*V
    B=math.lcm(720,comb(20,3))
    ub=lb=F(0);slacks=[];base=F(0)
    for h in range(21):
        gate=np.array([k*(9*(C-comb(20-h,4))-l*comb(h,4)) for k,l in np.ndindex(10,10)],object)
        rhs=np.array([max(K*h*(B//720)-comb(h,3)*(B//comb(20,3)),h*(K-J)*(B//720)) for K,J in np.ndindex(37,37)],object)
        H=mat*gate[None,:]
        a=y[:,h,:].flatten()
        residual=B*(H@a)-m*s*rhs
        assert min(residual)>=0
        slacks+=residual.tolist()
        cost=wt[:,h,:].flatten()
        if rebuild:
            cf=np.array(cost/step,float)
            A=np.asarray(H/m,float)
            sol=linprog(np.r_[.88*cf,1.12*cf]*1e5,A_ub=-1e3*np.column_stack((A,A)),b_ub=-1e3*np.array(rhs/B,float),bounds=(0,.5),method='highs-ds')
            assert sol.success
            d['lam'].append([int(round(-x*.01*L)) for x in sol.ineqlin.marginals])
        z=np.array(d['lam'][h],object)
        assert all(type(v)==int and v>=0 for v in z)
        reduced=25*step*(z@H)
        lb+=F(z@rhs,L*B)+F(sum(min(r*w*m*L-v,0) for r in (22,28) for w,v in zip(cost,reduced)),2*25*step*m*L)
        ub+=F(sum(w*(22*min(v,s//2)+28*max(0,v-s//2)) for v,w in zip(a,cost)),25*s*step)
        for k,l in np.ndindex(10,10):
            num=max(F(0),F(k*h,180)-F(comb(h,3),comb(20,3)),F(h*(k-l),180))
            x=num*V/gate[10*k+l] if num else F(0)
            assert 0<=x<=1
            base+=F(cost[10*k+l],step)*(x-F(3,25)*min(x,1-x))
    print('wide',len(slacks),'tight',slacks.count(0),'smallest positive',float(F(min(x for x in slacks if x),B*m*s)))
    print('baseline, lower, upper, gap, improvement',*[float(v) for v in [base,lb,ub,ub-lb,1-ub/base]])
    assert lb<=ub<=base
    if rebuild:save(path,d)
if __name__=='__main__':run('--solve' in sys.argv)
