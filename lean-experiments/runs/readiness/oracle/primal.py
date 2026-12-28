"""Construct matching feasible gains for each reported one-score projection."""
from certificate import *
from scipy.optimize import minimize
def witness(row):
    w=np.array(list(map(float,row[0]['weights'].split(','))))
    out=max(row[1],key=lambda r:r['upper'])
    n=out['n'];aw=F(out['AW']);lz=np.log(np.array(coeff(n),float))
    def moment(z):
        a,x,b,y,p=z
        return np.array([p,1-p])@law(np.array([[a,x,1,0,0],[b,0,y,0,0]]))
    def gap(z):
        p=moment(z);h=p[4]+p[5]
        return np.log(max(1e-30,w@p[:9]))+(logsumexp(lz+np.arange(17)*np.log(max(h,1e-30)))-np.log(float(aw)))/n
    opts=[]
    for start in [[.35,.2,.7,.75,1],[.2,.65,.8,.8,.7],[.14,.6,.85,.8,.65],[.35,.15,.8,.5,.85]]:
        res=minimize(lambda z:-moment(z)[-1],start,method='SLSQP',constraints={'type':'ineq','fun':lambda z:gap(z)-1.e-9},bounds=[(0,1)]*5,options={'ftol':1e-13,'maxiter':200})
        if gap(res.x)>0:opts.append(res)
    z=min(opts,key=lambda r:r.fun).x
    a,x,b,y,p=[F(round(float(v)*1e11),10**11) for v in z]
    def type_point(a,x,y):
        q=a*x+(1-a)*y
        def atom(t):
            u=t*(1-t)
            return np.array([(1-t)**2,t**3,2*u*(1-q),t*u*(1-q),F(3,2)*q*u,F(3,2)*q*u*t,
                             q*u*(1-t)/2,F(0),F(0),t*max(F(0),q-t*t)],object)
        return a*atom(x)+(1-a)*atom(y)
    vals=p*type_point(a,x,F(1))+(1-p)*type_point(b,F(0),y)
    H=sum(vals[4:6]);M=sum(v*F(w) for v,w in zip(vals,row[0]['weights'].split(',')))
    assert sum(vals[:9])==1 and M**n*sum(c*H**j for j,c in enumerate(coeff(n)))>=aw
    upper=F(out['exact'])
    assert vals[-1]<=upper
    return dict(model=row[0]['model'],score=row[0]['score'],alpha=row[0]['alpha'],lower=float(vals[-1]),upper=float(upper),
        gap=float(upper-vals[-1]),a=str(a),x=str(x),b=str(b),y=str(y),p=str(p))
if __name__=='__main__':
    z=[witness(row) for row in json.loads((D/'dual.json').read_text())]
    save('projection.csv',z)
    for v in z:print(list(v.values())[:6])
