"""Use the first two distinct trial indices per repeated theorem. Descriptive only."""
from model import *
from math import sqrt,log
from profile import save
def recount(m):
    rows=[r for r in csv.DictReader((D.parent/'findings'/f'{m}-draws.csv').open()) if int(r['counted'])]
    first={};pairs=[];amb=0
    for r in rows:
        k=r['pid']
        if k not in first:first[k]=r
        elif first[k] is not None:
            a=first[k];first[k]=None
            v=[a['A'],r['A']]
            pairs.append(dict(model=m,pid=k,i=a['index'],j=r['index'],A=v[0],newA=v[1],
              q2lo=int(all(s not in ('solved','unknown') for s in v)),q2hi=int('solved' not in v),
              skipped=int(a['route']=='AST' and a['T']!='unknown')))
    K=len(pairs)
    # For fixed k the first k doubletons are a permutation sample. Apply Hoeffding and
    # spend alpha/(2*k*(k+1)) per tail for arbitrary k observed at the protocol stop.
    rad=sqrt(log(2*K*(K+1)/.05)/(2*K))
    lo=sum(x['q2lo'] for x in pairs);hi=sum(x['q2hi'] for x in pairs)
    print(m,K,lo,hi,lo/K,hi/K,max(0,lo/K-rad),min(1,hi/K+rad),sum(x['skipped'] for x in pairs))
    return pairs
if __name__=='__main__':save('repeats.csv',recount('goedel')+recount('deepseek'))
