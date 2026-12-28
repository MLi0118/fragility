from data import *
import sys
sys.path.insert(0,str(D.parent/'design2/multilevel'))
from worlds import worlds,gain
def synthetic(name,t):
    w,x,q=worlds[name]
    m=t+1;M=2*t+4
    p=(binom.pmf(np.arange(m+1)[:,None],m,q)*w)@binom.pmf(np.arange(M+1)[:,None],M,x).T
    vals=dict()
    for k,h in np.ndindex(p.shape):
        d,u,v=coeff(t,k,h)
        kp=p[k,h]
        for a,b in [('raw',d),('new',max(d,0)),('old',ordered_coeff(t,k,h)),('lower',lower_coeff(t,k,h)),('all',u),('thin',v)]:
            vals[a]=vals.get(a,0)+kp*float(b)
        for mode,den in [('all',u),('thin',v)]:
            half=quant(score(t,k,h,mode))[1]
            vals[mode+'half']=vals.get(mode+'half',0)+kp*float(half*den)
    assert abs(vals['raw']-2*(w@(x*(q-x*x))))<1e-10
    g=gain(name)
    assert vals['lower']<=2*g+1e-10 and vals['new']>=2*g-1e-10
    return dict(name=name,t=t,G=g,**vals)
if __name__=='__main__':
    rows=[synthetic(name,t) for name in ['P','Q','R','deepseek-0','deepseek-1','tie0.01','tie0.02','null'] for t in [0,1,2,4,8,12,16,32]]
    save('synthetic.csv',rows)
    for r in rows:
        if r['t'] in [4,16]:print(r['name'],r['t'],*[round(r[k]*(100 if k=='G' else 50),3) for k in ('G','lower','new','old','all','thin','allhalf')])
