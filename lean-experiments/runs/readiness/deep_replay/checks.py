from analyze import *
from math import comb as choose
for t in range(1,6):
    total=Counter()
    remain=Counter()
    for seq in itertools.product([0,1],repeat=t*3):
        p=np.array(seq).reshape(t,3)
        key=(t,p[:,0].sum(),p[:,1:].sum())
        total[key]+=1
        remain[key]+=int(walk(p)[0] is None)
    for key in total:
        assert abs(survival(*key)-remain[key]/total[key])<1e-12
    print('exhaustive survival check through',t,'steps',sum(total.values()))
for t in [1,4,8,16]:
    m=np.array([[survival(t,f,h) for f in range(t+1)] for h in range(2*t+1)])
    for name in ['P','Q','R','deepseek-0','deepseek-1']:
        assert abs(m.ravel()@pmf(name,t)+curve(name,t)[-1]-1)<1e-11
print('all five synthetic clearance laws match count-averaged survival')
assert step([1,-1,0])==1 and step([0,1,-1]) is None and step([-1,0,0]) is None
assert walk([[0,1,1],[-1,1,1]])==(1,None)
for i,m in enumerate(['goedel','deepseek']):
    arr=np.random.default_rng(123).integers(2,size=(16-i,16,3))
    slot=np.random.default_rng(912).integers(12,size=arr.shape)
    assert len(permute(arr,slot,13))==7
    assert len(fit(m,arr))==3-i
print('diagnostic smoke tests passed')
