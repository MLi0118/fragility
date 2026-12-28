"""CPU-only deterministic tests. Fake tokens and labels, no inference."""
from fractions import Fraction as F
from math import prod,comb
from itertools import product
from unittest.mock import patch
import tempfile
from pathlib import Path
import run_study as study
import review_study as review
from live import *
from policy import decision

def expected(a,b,s,t,coin):
    if a and s:return 'AS',0
    if not a and not s:return ('ASTB',1-b) if t else ('AST',0)
    if b or coin:return 'ASB',1-b
    return 'ASBT',1-t

class Mock:
    eos=[99]
    def __init__(self,m=None):self.cpu=self;self.timings=[]
    def prompt(self,s):return s
    def ids(self,s):return [5]
    def segment(self,jobs,t,label):
        return [dict(tokens=[1]*(ENDS[t]-t)) for j in jobs]

class ScriptedJudge:
    def __init__(self,outcomes):self.it=iter(outcomes)
    def check(self,row,tokens,duplicate):
        assert len(tokens)==256
        return dict(status={None:'unknown',0:'failed',1:'solved'}[next(self.it)])

def example(i=0):
    return make_trial(Mock(),'mock','none',i,dict(statement='x'))

def exercise():
    checked=0
    for a,b,s,t,coin in product(range(2),repeat=5):
        route,hit=expected(a,b,s,t,coin)
        ys=dict(A=a,B=b,S=s,T=t)
        labels=[ys[k] for k in route]
        for limit in range(3,7):
            c=example()
            c['coin']=coin
            audit(Mock(),ScriptedJudge(labels),[c],available=limit)
            assert c['cost']<=limit
            if charge(route)>limit:
                assert c['partial'] and 'hit' not in c
            else:assert (c['route'],c['hit'])==(route,hit)
            checked+=1
        for i in range(len(route)):
            c=example()
            c['coin']=coin
            audit(Mock(),ScriptedJudge(labels[:i]+[None]),[c])
            assert c['hit']==1 and c['route']==route[:i+1]
            checked+=1
    for q,x in product([F(i,16) for i in range(17)],repeat=2):
        p=0
        for a,b,s,t,coin in product(range(2),repeat=5):
            w=prod((1-v if j else v) for j,v in zip((a,b,s,t,coin),(x,q,x,x,F(1,4))))
            p+=w*expected(a,b,s,t,coin)[1]
        assert p==F(3,2)*q*x*(1-x*x)
    print('control-flow, censoring and unknown checks',checked,'exact polynomial grid',289)
    p=F(3,2)*F(20032,1000000)
    size=sum(comb(805,j)*p**j*(1-p)**(805-j) for j in range(17))
    assert size<F(1,20)
    print('size upper bound',float(size))
    # Exercise the actual batch loop on scripted fake labels, including resumption.
    scenarios={'clear':('certified',0),'fail':('inconclusive_hits',17),
               'cap':('inconclusive_budget',0),'boundary':('certified',16),'late':('inconclusive_hits',17)}
    for kind,(stop,k) in scenarios.items():
        class Script:
            def __init__(self,m):pass
            def __enter__(self):return self
            def __exit__(self,*a):pass
        def fake(dec,judge,cases,available):
            for c in cases:
                i=c['index']
                hit=kind=='fail' or (kind in ('late','boundary') and i<16) or (kind=='late' and i==804)
                ys=([0,0,1,0] if hit else ([0,0,1,1] if kind=='cap' else [1,1]))
                audit(dec,ScriptedJudge(ys),[c],available=available)
                available-=c['cost']
        with tempfile.TemporaryDirectory() as d,patch.object(study,'guard',lambda *args:None),patch.object(study,'check',lambda:None),patch.object(study,'sha',lambda f:'mock'),patch.object(study,'Decoder',Mock),patch.object(study,'Judge',Script),patch.object(study,'audit',fake):
            from contextlib import redirect_stdout
            import io
            with redirect_stdout(io.StringIO()):
                folder=Path(d)/'confirmation'/'goedel'
                folder.mkdir(parents=True)
                study.run('goedel',folder)
                first=read(folder/'result.json')
                study.run('goedel',folder)
                assert first==read(folder/'result.json')
                (Path(d)/'population.json').symlink_to(HERE/'population.json')
                with patch.object(review,'HERE',Path(d)),patch.object(review,'CPU',Mock),patch.object(review,'sha',lambda f:'mock'),patch.object(review,'guard',lambda *args:None):
                    alt=review.review('goedel')
                    assert all(alt[k]==v for k,v in first.items())
            assert first['result']==stop and first['hits']==k and first['spent_half']<=3300
            print(kind,first)
    pool=read(HERE/'population.json')
    dev=read(HERE/'dev.json')['rows']
    assert len(pool)==1888 and len(dev)==24
    for key in ('problem_id','template_sha'):
        assert len({x[key] for x in pool+dev})==len(pool)+len(dev)
    # Equal theorem IDs in the with-replacement population get fresh streams.
    reps=study.indices('mock','deepseek',len(pool))
    assert len(set(reps))<805
    allseeds=[stream(example(i),arm,t) for i in range(805) for arm in 'ABST' for t in ([128] if arm in 'ST' else ENDS)]
    assert len(set(allseeds))==len(allseeds)
    print('all checks passed')
if __name__=='__main__':exercise()
