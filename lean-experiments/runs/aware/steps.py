from score import *

def proposals(r):
    yield 'bare','  '+CLOSE
    if not r['b']:return
    blocks=inspect(r['b'])
    base=next(len(l)-len(l.lstrip()) for l in r['b'].splitlines() if l.strip() and not l.strip().startswith('--'))
    for j in range(1,len(blocks)+1):
        prefix=''.join(x['text'] for x in blocks[:j])
        if not prefix.endswith('\n'):prefix+='\n'
        yield j,prefix+' '*base+'all_goals ('+CLOSE+')'

def pairs(end=176):
    return [r for r in fresh(end) if r['cap']==256 and r['model'] in ('concise','aware')]

def jobs(end):
    return [(r['s'],b) for r in pairs(end) for _,b in proposals(r)]

def score():
    rows=[];details=[]
    for r in pairs():
        v=record(r);s=r['s']
        trials=[(j,b,cache(s,b)) for j,b in proposals(r)]
        base=v['root'] or int(trials[0][-1]['ok'])
        wins=[]
        for j,b,x in trials:
            assert x is not None
            details.append(dict(pid=r['pid'],model=r['model'],step=j,key=sha(s+'\n'+b),ok=int(x['ok']),seconds=x['seconds']))
            if j!='bare' and x['ok']:wins.append(j)
        if v['has_prefix'] and not v['raw']:
            assert proposal(r['b']) in [b for _,b,x in trials[1:]]
        checks=1;seconds=v['root_s']
        if not v['root']:
            checks+=1;seconds+=trials[0][-1]['seconds']
        if not base:
            checks+=1;seconds+=v['raw_s']
            if not v['raw']:
                for j,b,x in trials[1:]:
                    checks+=1;seconds+=x['seconds']
                    if x['ok']:break
        raw=v['raw'];anywin=int(bool(wins))
        rows.append(dict(pid=r['pid'],model=r['model'],split=r['split'],raw=raw,baseline=v['prefix'],
            strong_root=base,root_raw=base or raw,blocks=len(trials)-1,valid_steps=len(wins),first=min(wins,default=0),
            has_win=anywin,nontrivial=(1-base)*anywin,exclusive=(1-base)*(1-raw)*anywin,
            fixed_exclusive=(1-base)*(1-raw)*v['prefix'],extra=(1-base)*(1-v['prefix'])*anywin,
            best=base or raw or anywin,checks=checks,seconds=seconds,output=(1-base)*r['n']))
    export('steps',rows);export('step_checks',details)
    out=[];comparisons=[]
    for g in ('both','valid','workbook'):
        groups=[]
        for m in ('aware','concise'):
            group=sorted((r for r in rows if r['model']==m and g in ('both',r['split'])),key=lambda a:a['pid'])
            groups.append(group)
            out.append(dict(split=g,model=m,n=len(group),**{k:sum(r[k] for r in group) for k in rows[0] if k not in ('pid','model','split','first')}))
        a,b=groups
        assert [r['pid'] for r in a]==[r['pid'] for r in b]
        for k in ('nontrivial','exclusive','best','fixed_exclusive'):
            comparisons.append(dict(split=g,metric=k,**test([r[k] for r in a],[r[k] for r in b])))
    export('steps_summary',out);export('steps_tests',holm(comparisons))
if __name__=='__main__':
    if 'follow' in sys.argv:
        from follow import until
        for end in (90,176):
            until(lambda:f'verified all samples through {end}' in (D/'follow.log').read_text())
            batch(jobs(end),2 if end==90 else 3)
    elif 'check' in sys.argv:batch(jobs(176),3)
    else:score()
