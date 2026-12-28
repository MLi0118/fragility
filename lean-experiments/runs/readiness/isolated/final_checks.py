"""Read-only frozen-record checks, plus missingness regression on small binary completions."""
from protocol import *
from strata import verified,route,next_arm
from strata_report import feasible,check
from dual_check import run
from inspect_runs import choices
from intervals import independent
from lower import grid
import csv
def validate():
    assert sha(D/'freeze.json')=='1e396c209b1ca232094ace5b3dfd5780ad2e4fb7a85c56c37dd1ad8731ffacad'
    assert sha(D/'auxiliary.json')=='0605b005ae7c0889b41bf0cc303a55aa25ca630939114b37d97777c59c9126d0'
    assert sha(D/'strata-lock.json')=='7ae6748c04788f6b498850279d6dd61807e71d91831799b4250e92576ee52f8c'
    aux=read(D/'auxiliary.json')
    assert aux['note']==sha(D/'AUXILIARY.md') and aux['code']==sha(D/'lower.py') and len(aux['raw'])<20
    assert all(sha(D/'dm'/f'raw-{i:04}.json')==x for i,x in enumerate(aux['raw']))
    p={t:verify(t) for t in SET};p['sd']=verified('sd')
    assert len({z['master'] for z in p.values()})==len(p)
    for tag,c in p.items():
        end=read(D/tag/'done.json');data=read(D/(tag+'-results.json'))
        assert not list((D/tag).glob('*.error')) and not (D/tag/'overrun.json').exists()
        assert end['work']==data['work']<=c['cap'] and c['n']==data['n']
        assert sum(1 for _ in csv.DictReader((D/(tag+'-results.csv')).open()))==c['n']
        assert len(list((D/tag).glob('raw-*.json')))==len(list((D/tag).glob('lean-*.json')))==end['batches']
        assert all(len(list(csv.DictReader((D/(tag+'-diagnostics.csv')).open())))==11 for tag in p)
        print(tag,c['n'],end['batches'],end['work'])
    for w in [False,True]:
        for g in [F(0),F(1,8),F(1,4)]:
            assert all(independent(8,*c,w,g)==v for c,v in grid(w,g).items())
    run();check()
def missing():
    rng=random.Random(901762)
    def bits(a):return (0,1) if a is None else (a,)
    n=0
    for live,mid in [(False,False),(True,False),(True,True)]:
        for s0 in itertools.product([0,1,None],repeat=4 if mid else 1):
            s=list(s0) if mid else list(s0)*4
            for b,e in itertools.product([0,1,None],repeat=2):
                state=(s,live,mid);v={'B':b,'E':e}
                first=route(state)
                both=bool(first and next_arm(state,first,v[first]))
                g={first:v[first]} if first else {}
                if both:g=v
                potential=[]
                for completed in itertools.product(*map(bits,s0)):
                    j=sum(completed)*(1 if mid else 4)
                    for q,z in itertools.product(bits(b),bits(e)):
                        if live and q and (0<j<4 or (j==4 and z==0)):potential.append((j,z))
                assert eligible(*state,b,e)==bool(potential)==eligible(*state,g.get('B'),g.get('E'))
                if potential:assert both and requests(*state)=='BE'
                if not potential:continue
                tape=[{a:rng.randrange(2) for a in 'BEST'} for t in range(8)]
                for _ in range(6):tape[rng.randrange(8)][rng.choice('BEST')]=None
                arms=[row[a] for row in tape for a in 'BEST']
                repeat=set()
                for j,z in potential:
                    for word in itertools.product(*map(bits,arms)):
                        repeat.add((j,1+sum(word[0::4]),j+(sum(word[2::4])+sum(word[3::4]) if mid else 16),z+sum(word[1::4])))
                assert repeat==set(attainable(*state,b,e,tape))
                assert {r[1:] for r in repeat}==set(feasible(state,g,tape,8))
                n+=1
    print('all 783 screen patterns with 3 grades, triggered completion checks',n)
if __name__=='__main__':
    assert __debug__
    validate();missing()
