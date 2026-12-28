"""Direct binomial ratio and exact denominator at each stratified boundary."""
from protocol import *
from independent import bound
from concurrent.futures import ProcessPoolExecutor
def calc(arg):
    t,x,pt,den,s=arg
    p=(F(242*x,10000)-F(317908,10**6))/240
    v,j=bound(4800,pt,p.numerator,p.denominator)
    print(t,x,pt,j,float(v),den*v<=1,flush=True)
    assert (den*v<=1)==s
    return float(v)
if __name__=='__main__':
    stats=read(D/'strata-lock.json')
    tasks=[]
    for t,den in [('8',80),('16',40)]:
        if 'cut' in sys.argv:
            k=stats['cuts'][t]
            tasks.extend([(t,200,k+x,den,not x) for x in (0,1)])
        else:
            stat=read(D/'sd-results.json')[t]
            a=int(round(stat['upper_pp']*100));pt=stat['points']
            tasks.extend([(t,a-x,pt,den,not x) for x in (0,1)]+[(t,200,pt,den,stat['passed'])])
    with ProcessPoolExecutor(max_workers=4,mp_context=__import__('multiprocessing').get_context('spawn')) as pool:
        out=list(pool.map(calc,tasks))
        if 'cut' not in sys.argv:
            for i,t in [(2,'8'),(5,'16')]:assert abs(out[i]-read(D/'sd-results.json')[t]['p_upper'])<1e-15
