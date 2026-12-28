"""Optional LP to discover rational prices. Not needed to check them."""
from independent import *
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

def search(L,charge=path_cost):
    hs=histories(L)
    ids={h:i for i,h in enumerate(hs)}
    keys=sorted({t for h in hs for t in monomials(h)})
    idx={k:i+len(ids) for i,k in enumerate(keys)}
    cols=[];rows=[];data=[];rhs=[]
    def line(row,cost=0):
        for i,x in row.items():
            rows.append(len(rhs))
            cols.append(i)
            data.append(x)
        rhs.append(float(cost))
    for h in hs:
        if h:
            c=charge(h)*likelihood(h)
            line({ids[h]:1},c)
            line({ids[h]:1,**{idx[k]:v for k,v in monomials(h).items()}},c)
        if len(h)<L:
            for a,b in branches(h):line({ids[h]:1,ids[a]:-1,ids[b]:-1})
    A=coo_matrix((data,(rows,cols)),shape=(len(rhs),len(hs)+len(keys))).tocsr()
    for scale in ([1.7,2.65] if L==3 else [1.32,1.82]):
        obj=np.zeros(A.shape[1])
        obj[0]=-1
        for t,v in target(L).items():obj[idx[t]]=-v*scale
        r=linprog(obj,A,rhs,bounds=(None,None),method='highs')
        assert r.success
        w={k:round(r.x[i]*10**6) for k,i in idx.items() if abs(r.x[i])>0.5e-6}
        c,s=price(L,{k:R(v,10**6) for k,v in w.items()},charge)
        print(L,scale,-r.fun,float(c),float(s),w)
if __name__=='__main__':
    search(3)
    search(4)
    search(4,negative_cost_mgf)
