"""Feasible zero-gain and >=2 point finite populations for every completion."""
from solver import *
from profile import save
from allmarks import simple
def zero(c):
    # Every nonterminal type has X=v with probability v*r and X=0 otherwise.
    def pop(z):
        mass=z[:3];v=z[3:6];r=z[6:9];t=z[9:]
        a=1-v*r
        pts=np.array([[a[i],0,v[i],l,0] for i in range(3) for l in [0,1]]+[[0,0,1,0,1]])
        probs=np.r_[(mass[:,None]*np.array([1-t,t]).T).ravel(),1-sum(mass)]
        return probs,pts
    def fun(z):
        p,pts=pop(z)
        return obj(c,p@law(pts))
    x0=np.array([.45,.25,.15,.96,.8,.25,.99,.6,.5,.6,.55,.7])
    x=minimize(fun,x0,method='SLSQP',bounds=[(0,1)]*12,constraints=dict(type='ineq',fun=lambda z:1-z[:3].sum()),
        options={'ftol':1e-11,'maxiter':500})
    probs,pts=pop(x.x)
    # Guard the zero-gain boundary against roundoff (1-a <= v).
    pts[:,0]=np.maximum(pts[:,0],np.minimum(1.,1-pts[:,2]+1.e-13))
    return integer(probs,pts)
def integer(probs,pts):
    counts=np.maximum(np.array(probs)*1888,0)
    nums=np.floor(counts).astype(int)
    nums[np.argsort(nums-counts)[:1888-sum(nums)]]+=1
    assert sum(nums)==1888 and min(nums)>=0
    m=nums@law(np.array(pts))/1888
    return m,dict(nums=nums.tolist(),pts=np.array(pts).tolist())
def main():
    fits=json.loads((D/'fits.json').read_text())
    res=[];proof={}
    for n,d in fits.items():
        if n.endswith('-0'):continue
        c=np.asarray(d['mle']['c'])
        lb=d['mle']['loss']-sum(c)*(d['mle']['dual_cap']-1)
        g0,low=zero(c)
        assert abs(g0[-1])<1e-12
        x=d['null_witness']
        g2,high=integer(x['weights'],x['pts'])
        if g2[-1]<.02:
            x=fit(c,x['t']+.002)
            g2,high=integer(x['weights'],x['pts'])
        assert g2[-1]>=.02
        res.append(dict(label=n,zero_relative_likelihood=np.exp(lb-obj(c,g0)),large_gain=g2[-1],
                   large_relative_likelihood=np.exp(lb-obj(c,g2))))
        proof[n]=dict(low=low,high=high)
    save('finite.csv',res)
    (D/'finite.json').write_text(json.dumps(proof,indent=1))
    for m in ('goedel','deepseek'):
        print(m)
        for k in ['zero_relative_likelihood','large_relative_likelihood']:
            vals=[v[k] for v in res if v['label'].startswith(m)]
            print(k,min(vals),max(vals))
if __name__=='__main__':main()
