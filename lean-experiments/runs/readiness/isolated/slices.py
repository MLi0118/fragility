from shape import *
def sliced(r,penalty=.12):
    d=9*r
    weights=(.4*planning(hist('external'))+.4*planning(hist('goedel'))+.2/np.prod(shape))*V
    M=lift(9,d,False)
    A=kron(M,M,format='csr')
    y=np.zeros(shape,int)
    for h in range(1,21):
        sel=G[:,h,:].ravel()>0
        b=np.maximum(A@(P[:,h,:]/W[:,h,:]).ravel(),A@(B[:,h,:]/W[:,h,:]).ravel())
        H=A[b>0,:][:,sel].multiply(V[:,h,:].ravel()[sel][None,:]).tocsr()
        c=weights[:,h,:].ravel()[sel]
        cost=np.r_[c*(1-penalty),c*(1+penalty)]
        res=linprog(cost*1e5,A_ub=-1000*hstack([H,H],format='csr'),b_ub=-1000*b[b>0],bounds=(0,.5),
          method='highs-ds',options=dict(primal_feasibility_tolerance=1e-8))
        assert res.success
        ans=np.zeros(100,int)
        ans[sel]=np.clip(np.ceil((res.x[:len(c)]+res.x[len(c):])*S),0,S)
        y[:,h,:]=ans.reshape(10,10)
    for i in range(12):
        tab=dict(degree=[d,20,d],scale=S,penalty=penalty,scores=y.ravel().tolist())
        test=exact(tab)
        if test.min()>=0:break
        for j,h,l in np.argwhere(test<0):
            for a in range(max(0,j-d+9),min(j+1,10)):
                for b in range(max(0,l-d+9),min(l+1,10)):
                    if G[a,h,b]>0:y[a,h,b]=min(S,y[a,h,b]+10**i)
    assert test.min()>=0
    print(r,penalty,test.size,(test==0).sum(),'proxy',np.sum(weights*BASE),np.sum(weights*y/S))
    return tab
if __name__=='__main__':
    for r in (2,4,6):
        tab=sliced(r)
        (D/f'sliced-{r}.json').write_text(json.dumps(tab))
