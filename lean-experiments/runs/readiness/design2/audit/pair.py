"""Construct two 1888-site planning worlds with similar shallow records."""
from nearby import *
from scipy.optimize import least_squares
def rounding(w):
    w=np.array(w)*1888
    n=np.floor(w).astype(int)
    n[np.argsort(n-w)[:1888-sum(n)]]+=1
    return n
def pack(P,n):
    return dict(pts=np.round(P,9).tolist(),counts=n.tolist())
f=fits['goedel-0']['mle']
P=np.round(np.array(f['pts'],float),9);n=rounding(np.array(f['weights'],float))
Y=mat(P,32)@n/1888
out={'P':pack(P,n)}
for label in ['0.025','0.1']:
    d=json.loads(Path('goedel-adverse.json').read_text())[label]
    Z=np.array(d['pts'])
    N=rounding(d['weights'])
    target=np.array(d['cells'])[:11]+Y[:11]-np.array(d['ref'])[:11]
    # Keep near-ties and the endpoint tags, adjust interior probabilities.
    m=np.where((Z[:,0]>.03)&(Z[:,0]<.99)&(abs(Z[:,0]+Z[:,2]-1)>1e-6))[0]
    def change(v):
        p=Z.copy();p[m,0]=v
        return p
    def fun(v):
        moments=mat(change(v),1)[:11]@N/1888
        return np.r_[100*(moments-target)*np.r_[1/np.sqrt(target[:9]),1e4,1e4],v-Z[m,0]]
    res=least_squares(fun,Z[m,0],bounds=(0,1),max_nfev=300)
    sol=change(res.x)
    out[label]=pack(sol,N)
for label,item in out.items():
    A=mat(np.array(item['pts']),32)@item['counts']/1888
    print(label,A[9:],(A-Y)[:11],rel_entr(Y[:9],A[:9]).sum(),binom.cdf(14,544,A[-1]))
Path('pair.json').write_text(json.dumps(out,indent=1))
