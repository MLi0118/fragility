"""Independent read of existing development records. No generation or verification."""
from pathlib import Path
from collections import Counter
import json
import itertools
def read(path):
    return json.loads(path.read_text())
def possible(status):
    return (0,1) if status=='worker_limit' else (int(status=='solved'),)
def check(model,eos):
    root=Path(__file__).resolve().parents[2]/'phase4'/model
    counts=Counter()
    seeds=set()
    for path in sorted((root/'raw').iterdir()):
        def verdict(arm):
            rec=read(path/(arm+'.json'))
            assert rec['seed'] not in seeds
            seeds.add(rec['seed'])
            assert rec['cap']==(1536 if arm in ('a','b') else 768)
            tokens=rec['tokens']
            assert not set(tokens[:-1]).intersection(eos)
            assert len(tokens)==rec['cap'] or tokens[-1] in eos
            v=read(root/'verified'/path.name/f'{arm}_{len(tokens)}.json')
            assert v['stopped']==(tokens[-1] in eos)
            return tokens,v['status']
        counts['N']+=1
        a,A=verdict('a')
        _,B=verdict('b')
        live=len(a)>768
        counts['nonterminal']+=live
        if live and A!='solved':counts['live_failed']+=1
        if not (path/'keep1.json').exists():
            assert not (path/'keep2.json').exists()
            if live:
                assert A=='solved'
                counts['live_solved_without_probes']+=1
            else:assert a[-1] in eos
            continue
        assert live
        counts['probed']+=1
        y=[A,B,verdict('keep1')[1],verdict('keep2')[1]]
        def event(a,b,c,d):
            return (1-a)*(1-b)*max(c,d)
        hits=[event(*z) for z in itertools.product(*map(possible,y))]
        counts['observed']+=hits[0]
        counts['least']+=min(hits)
        counts['most']+=max(hits)
        if min(hits)!=max(hits):
            print('sensitive',model,path.name,y)
    assert counts['N']==240
    print(model,dict(counts))
if __name__=='__main__':
    check('goedel',{151643,151645})
    check('deepseek',{100001})
