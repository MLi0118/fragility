"""How dependent are the results on tickets? Also bound the early action contribution in expectation."""
from scores import *
from verify_extension import v
import csv,numpy as np
for tag in ['external','goedel','prior']:
    prior=tag=='prior'
    for name in (['mid'] if prior else ['mid','wide']):
        rows=list(csv.DictReader((D/'fresh'/(tag+'-'+name+'.csv')).open()))
        d=list(csv.DictReader((O/'test-scores.csv' if prior else D/(tag+'-scores.csv')).open()))
        m=np.array([1.]);total=0;cost=0;early=0
        for i,(r,x) in enumerate(zip(rows,d,strict=True)):
            assert int(r['i'])==i
            if r['affected']=='True':
                y=F(1)
                if name=='wide':early+=1
            elif prior:y=F(int(x['raw']),10**7)
            elif not x['K']:y=F(0)
            elif name=='mid':y=F(x['mid'])
            else:
                k,h,l=[int(x[u]) for u in 'KHL']
                y=multi(k,h,l)
                early+=max(0,F(h*(k-l),180))/v(9,20,k,h,l)
            if not y:continue
            total+=y
            units=(2*y.numerator*S+y.denominator-1)//y.denominator
            q=np.zeros(21);q[0]=max(0,S-units)/S;q[9]=min(units,2*S-units)/S;q[20]=max(0,units-S)/S
            assert abs(q.sum()-1)<1e-12
            m=np.convolve(m,q)
        cut=1043 if prior else 986 if name=='mid' else 419
        print(tag,name,'proxy pp',round(float(total/len(d))*(50 if name=='mid' else 100),5),'range',np.flatnonzero(m>0)[[0,-1]],'ticket probability',m[:cut+1].sum())
        if name=='wide':print('early-only upper proxy pp',float(early)*100/len(d))
