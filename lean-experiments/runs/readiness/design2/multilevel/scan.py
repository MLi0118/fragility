from engine import *
import time
def scan(name,B,seed):
    mx=2*B//4
    opts=[(nmin(j),j) for j in range(int(.04*mx)) if nmin(j)<=B/2.24]
    if len(opts)>36:opts=opts[::2]
    rows=[]
    for n,j in opts:
        a=trials(name,n,B,1,0,seed+n,reps=2400,cs=np.array([1000],np.int32))
        p=replay(a,B,j).mean()
        rows.append(dict(name=name,B=B,n=n,j=j,p=p))
    print(name,B,max(rows,key=lambda x:x['p']),flush=True)
    save(f'scan-{name}-{B}.csv',rows)
if __name__=='__main__':
    jobs=[('P',1650),('Q',1650),('R',1650),('deepseek-0',1650),('deepseek-0',3000),('tie0.01',3000),('R',3000),('R',5000),('Q',3000),('tie0.01',5000),('P',3000)]
    for j,(name,b) in enumerate(jobs):scan(name,b,2099328+j*1000)
