from optimize import *
import ctypes as ct
def sample(z,m,opts,seed=739017,reps=2000,B=4000,K=0,L=0,err=0,depth=100000):
    lib=ct.CDLL(str(D/'replay.so'))
    ptr=ct.c_void_p
    fun=lib.test
    i=ct.c_int
    fun.argtypes=[ct.c_uint64,i,i,ptr,ptr,ptr,i,i,ptr,ptr,i,i,i,i,ct.c_double,ptr]
    fun.restype=None
    vals=[np.ascontiguousarray(v,dtype=np.float64) for v in z]
    nums=[np.ascontiguousarray(v,dtype=np.int32) for v in zip(*opts)]
    out=np.empty((reps,len(opts),3),np.int32)
    assert list(opts)==sorted(opts) and abs(sum(z[0])-1)<1.e-10
    fun(seed,reps,len(z[0]),*[v.ctypes.data for v in vals],m,len(opts),*[v.ctypes.data for v in nums],K,L,B,depth,err,out.ctypes.data)
    return out/2
def searchQ(label):
    z=load(label)
    rows=[]
    for m in [3,4]:
        opts=[(n,j) for n,j in plans(m,4000) if j<=45 and n>=250 and n<=1750]
        sims=sample(z,m,opts,seed=27101+m,reps=2000)
        for (n,j),v in zip(opts,sims.transpose(1,0,2)):
            row=dict(m=m,n=n,j=j)
            for col,key in enumerate(['queue','upper']):
                x=v[:,col]
                row[key+'80']=np.quantile(x,.8,method='inverted_cdf')
                for b in BUDGETS:row[key+str(b)]=np.mean(x<=b)
            rows.append(row)
    save('pool-'+label+'.csv',rows)
    for m in [3,4]:
        rr=[r for r in rows if r['m']==m]
        for key in ['queue80','queue1650','upper80']:
            print(label,key,min(rr,key=lambda r:r[key] if key.endswith('80') else -r[key]))
if __name__=='__main__':
    import sys
    searchQ(sys.argv[1])
