"""Check if solver-assisted successes were already complete, and if the bare solver suffices."""
from steps import *
from pathlib import Path

F=D/'ablation'
END='all_goals ('+CLOSE+')'
def plain(b):
    assert b.endswith(END)
    return b[:-len(END)].rstrip()
def key(s,b):return sha(s+'\n'+b)

def required():
    for path in sorted((D/'checked').glob('*.json')):
        v=read(path)
        s,b=v['statement'],v['body']
        if v['ok'] and b!=ROOTBODY and b.endswith(END):
            yield s,plain(b)
            yield s,'  '+CLOSE
def collect(n):
    F.mkdir(exist_ok=True)
    todo={key(s,b):(s,b) for s,b in required()}
    def one(k):
        s,b=todo[k]
        out=F/(k+'.json')
        if out.exists():return
        v=check(pool,s,b)
        other=check(separate,s,b) if v['ok'] else None
        if other:assert other['ok'] and other['audit']==v['audit']
        write(out,dict(statement=s,body=b,independent=other,**v))
    with Pool(n) as pool,Pool(n) as separate,ThreadPoolExecutor(n) as ex:
        list(ex.map(one,sorted(todo)))
    print('ablation checks ready',len(todo),flush=True)
def read_one(s,b):
    v=read(F/(key(s,b)+'.json'))
    assert v['statement']==s and v['body']==b
    if v['ok']:assert v['independent']['ok'] and v['audit']==v['independent']['audit']
    return int(v['ok'])
def breakdown():
    files=list(F.glob('*.json'))
    assert set(p.stem for p in files)=={key(s,b) for s,b in required()}
    print('Ablation:',len(files),'unique additional checks,',sum(read_one(s,b) for s,b in set(required())),'audited successes,',sum(bool(read(p).get('timeout')) for p in files),'failed workers')
    rows=[];totals=[];opp=[]
    for origin,src in [('fresh',fresh()),('archive',archived())]:
        by=defaultdict(list)
        for r in src:
            v=record(r)
            good=v['prefix'] and not v['raw'] and v['has_prefix']
            was=read_one(r['s'],plain(proposal(r['b']))) if good else 0
            bare=read_one(r['s'],'  '+CLOSE) if good else 0
            added=v['additional']
            distinct=int(added and good and not was and not bare)
            stats=dict(raw=v['raw'],fallback=v['prefix']-v['raw'],root_works=v['root'],added=added,
                       empty=added*(1-v['has_prefix']),redundant=int(added and was),
                       bare_suffices=int(added and good and not was and bare),distinct=distinct)
            assert added==sum(stats[k] for k in ('empty','redundant','bare_suffices','distinct'))
            by[r['model'],r['cap']].append(stats)
            rows.append(dict(origin=origin,model=r['model'],cap=r['cap'],pid=r['pid'],idx=r['idx'],**stats))
        for (m,t),g in by.items():
            totals.append(dict(origin=origin,model=m,t=t,streams=len(g),**{k:sum(r[k] for r in g) for k in g[0]}))
    export('mechanism',rows);export('mechanism_summary',totals)
    for r in pairs():
        s=r['s'];v=record(r)
        success=[];already=[];total=0
        for j,b in proposals(r):
            solved=cache(s,b)['ok']
            if j=='bare':base=int(v['root'] or solved);continue
            if solved:
                total+=1
                if read_one(s,plain(b)):already.append(j)
                else:success.append(j)
        opp.append(dict(model=r['model'],pid=r['pid'],split=r['split'],root=base,raw=v['raw'],blocks=total,
            needs_solver=len(success),complete=len(already),first_useful=min(success,default=0),
            useful=int(bool(success) and not base),exclusive=int(bool(success) and not base and not v['raw']),
            beyond_drop=int(bool(success) and not base and not v['prefix']),
            beyond_any_cut=int(bool(success) and not base and not v['raw'] and not already)))
    export('opportunity',opp)
    export('opportunity_summary',[dict(model=m,**{k:sum(r[k] for r in opp if r['model']==m) for k in ('root','raw','blocks','needs_solver','complete','useful','exclusive','beyond_drop','beyond_any_cut')}) for m in ['aware','concise']])
if __name__=='__main__':
    if 'check' in sys.argv:collect(int(sys.argv[2]))
    else:breakdown()
