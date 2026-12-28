"""Independent ledger recount. Only the standard library is needed."""
import csv,hashlib,json,sys,math
from pathlib import Path
from fractions import Fraction
from math import comb
from collections import defaultdict,Counter
D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
def key(*parts):return int(hashlib.sha256(json.dumps(list(parts)).encode()).hexdigest()[:32],16)
def average(t,k,h):
    # Average first over the matching of the 2t endings, then use the
    # closed form for randomizing the fresh outcomes relative to pairs.
    a=b=Fraction(0)
    for j in range(max(0,h-t),h//2+1):
        w=Fraction(comb(t,j)*comb(t-j,h-2*j)*2**(h-2*j),comb(2*t,h))
        d=Fraction((t-k)*j,(k+1)*(t-j+1))
        a+=w*max(0,1-d)
        b+=w*(int(k>j)-d*int(k+1>=j))
    return float(a),float(b)
def check(m):
    f=D/m
    plan=read(f/'plan.json')
    hist=D.parent/'confirmation'/m
    old=sum([read(g)['cases'] for g in sorted(hist.glob('group-*.json'))],[])
    target=[]
    for c in old:
        if c['hit']:target.append(c)
        if len(target)==17:break
    ids=[c['index'] for c in target if not any(z['status']=='unknown' for z in c['outcomes'].values())]
    assert ids==plan['ids']
    seeds={s['seed'] for c in old for arm in c['streams'].values() for s in arm}
    init=len(seeds)
    checks=Counter();paths=defaultdict(dict)
    for j,b in enumerate(plan['blocks']):
        data=read(f/f'block-{j:02}.json')['cases']
        scores=read(f/f'verdicts-{j:02}.json')['outcomes']
        for (i,t),c,v in zip(b,data,scores,strict=True):
            assert (i,t)==(c['index'],c['t']) and t not in paths[i]
            y={}
            for a in 'BST':
                tok=[] if a=='B' else old[i]['ends']['A'][:128]
                for z in c['streams'][a]:
                    assert z['input_hash']==hashlib.sha256(str(old[i]['prompt']+tok).encode()).hexdigest()
                    assert z['start']==len(tok)
                    s=key(key(plan['master'],m,'new',i,t),'R1' if a=='B' else a,len(tok))
                    assert s==z['seed'] and s not in seeds
                    seeds.add(s)
                    tok.extend(z['tokens'])
                assert tok==c['ends'][a]
                r=v[a]
                if r['status']=='solved':
                    assert all(r[k]['status']=='solved' for k in ['first','second'])
                    assert r['first']['verification']['audit']==r['second']['verification']['audit']
                    assert r['first']['body']==r['second']['body']
                checks[r['status']]+=1
                y[a]=None if r['status']=='unknown' else int(r['status']=='solved')
            paths[i][t]=[y[a] for a in 'BST']
    line={int(x['index']):x for x in csv.DictReader((D/f'{m}-flags.csv').open())}
    br={int(x['index']):x for x in csv.DictReader((D/f'{m}-bracket.csv').open())}
    assert set(line)==set(paths)==set(ids)
    for i,tape in paths.items():
        score=1;when=unc=None
        assert len(tape)==(128 if i==plan['tail'][0] else 32 if i in plan['tail'] else 16)
        for t in range(len(tape)):
            a,b,c=tape[t]
            if a is None or (None in [b,c] and 1 not in [b,c]):
                unc=t+1
                break
            score+=int(bool(b or c))-a
            if score==0:
                when=t+1
                break
        assert (str(when or ''),str(unc or ''))==(line[i]['cleared'],line[i]['censored'])
        if all(None not in tape[t] for t in range(16)):
            k=sum(1-tape[t][0] for t in range(16))
            h=sum(2-tape[t][1]-tape[t][2] for t in range(16))
            u,l=average(16,k,h)
            assert abs(u-float(line[i]['survival16']))<1e-10
            assert abs(l-float(br[i]['low_min']))<1e-10
    print(m,'old segments',init,'new segments',len(seeds)-init,'outcomes',checks,'recount OK')
    return seeds
seen=set()
for m in sys.argv[1:]:
    ss=check(m)
    assert seen.isdisjoint(ss)
    seen.update(ss)
