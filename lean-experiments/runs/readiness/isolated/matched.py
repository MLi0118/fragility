"""Exploratory equal weighting over four cells, separate resampling within each empirical workload."""
from protocol import *
from report import records
from scores import multi
from math import ceil
import numpy as np
from scipy.stats import norm
import csv
rng=np.random.default_rng(78546)
B=30000
def contrast(tag):
    observations=[]
    for i,(state,b,e,tape) in enumerate(records(tag)):
        cells=attainable(*state,b,e,tape)
        x=values(cells)['wide']/10**8
        y=ceil(max((multi(k,h,l) for j,k,h,l in cells),default=0)*10**8)/10**8
        observations.append([100*(x-y),18*(x-y)+2*(max(0,2*x-1)-max(0,2*y-1))])
    a=np.asarray(observations)
    g,n=np.unique(a,axis=0,return_counts=True)
    z=rng.multinomial(len(a),n/len(a),size=B)@g/len(a)
    print(tag,a.mean(0),np.percentile(z,[2.5,97.5],axis=0))
    return z
avg=sum(contrast(tag) for tag in SET)/4
print('equal-weight boot mean and interval',avg.mean(0),np.percentile(avg,[2.5,97.5],axis=0))
pool=population('dm')
remaining=[r for r in csv.DictReader((D/'dm-results.csv').open()) if pool[int(r['statement'])]['problem_id'] not in ('amc12a_2020_p4','amc12a_2008_p25')]
from calibrate import endpoint
tick=sum(int(r['wide_price']) for r in remaining)
print('historical follow-up sensitivity',len(remaining),tick,(240*endpoint(len(remaining),tick,1,40)+2*15.8954)/242)
