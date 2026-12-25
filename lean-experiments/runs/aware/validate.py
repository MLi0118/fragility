from steps import *

def inputs():
    count=0
    for stage in ['phase3c','phase4']:
        base=R/stage
        for k,v in read(base/'artifacts.json').items():
            f=ROOT/k
            if f.suffix=='.json' and f.is_relative_to(base):
                assert filehash(f)==v,k
                count+=1
    assert count==7181
    plan=read(D/'plan.json')
    assert plan['weights']==filehash(ROOT/'runtime/goedel-q8.gguf')
    for k,h in plan['hash'].items():
        assert filehash((ROOT if k in ['parsing.py','verifier.py'] else D)/k)==h,k
    assert build()==(plan['rows'],plan['jobs'])
    t=token();ds=Tokenizer.from_file(str(ROOT/'runtime/deepseek-prover/tokenizer.json'))
    total=0;sets=defaultdict(set)
    for r in archived():
        m,i,p=r['model'],r['idx'],r['pid']
        sets[m].add(p)
        if m=='3c':
            base=R/'phase3c';a=i
            d=read(base/'raw'/f'{p}.json')['draws'][i]
        else:
            base=R/'phase4'/m;a='ab'[i]
            d=read(base/'raw'/p/f'{a}.json')
            assert d['pid']==p and d['arm']==a
        ids=d['tokens'][:r['cap']]
        v=read(base/'verified'/p/f"{a}_{len(ids)}.json")
        tok=ds if m=='deepseek' else t
        raw=tok.decode(ids,skip_special_tokens=False)
        if r['stopped'] and m!='3c':
            marker=tok.id_to_token(ids[-1]);assert raw.endswith(marker)
            raw=raw[:-len(marker)]+'<|im_end|>'
        assert v['raw_sha']==sha(raw) and v['pid']==p and v['arm']==a
        if r['b']:
            pr=parse(dict(raw=raw,stopped=r['stopped']))
            assert pr['body']==r['b'] and pr['status']=='parsed'
        if r['raw']:assert v['verification']['ok'] and v['verification']['audit']
        total+=1
    assert total==8960 and sets['goedel']==sets['concise']==sets['deepseek']
    assert sets['3c'].isdisjoint(sets['deepseek'])
    print('Validated',count,'archive digests,',total,'endpoint views, frozen inputs, design, prompts, GGUF and executable')
def results():
    plan=read(D/'plan.json');assert len(list((D/'raw').glob('*.json')))==176
    assert not {j['pid'] for j in plan['jobs'][:90]} & {j['pid'] for j in plan['jobs'][90:]}
    for i,j in enumerate(plan['jobs']):
        d=read(D/'raw'/f'{i}.json')
        ids=d['ids']
        assert 0<len(ids)<=j['cap'] and (len(ids)==j['cap'] or d['stopped'])
        assert not {151643,151645}.intersection(ids[:-1]) and d['stopped']==(ids[-1] in (151643,151645))
    need={sha(s+'\n'+b) for s,b in jobs(176)}
    for r in list(archived())+list(fresh()):
        s,b=r['s'],r['b']
        if 'raw' not in r and b:need.add(sha(s+'\n'+b))
        if r.get('raw')!=1:need.add(sha(s+'\n'+proposal(b)))
        need.add(sha(s+'\n'+ROOTBODY))
        v=record(r)
        assert v['raw']<=min(v['prefix'],v['root_control']) and v['possible']==max(v['prefix'],v['root_control'])
    have={p.stem for p in (D/'checked').glob('*.json')}
    assert have==need,(len(need-have),len(have-need))
    passed=set();timeouts=0;retries=0
    for k in have:
        x=read(D/'checked'/(k+'.json'))
        assert k==sha(x['statement']+'\n'+x['body'])
        timeouts+=int(x.get('timeout',False));retries+=int(x.get('limit')==180)
        if x['ok']:
            passed.add(k)
            y=read(D/'audit'/(k+'.json'))
            assert x['audit'] and y['audit']==x['audit'] and y['ok']
    assert passed=={p.stem for p in (D/'audit').glob('*.json')}
    print('Verified 176 draws, 352 capped outcomes and',len(have),'unique checks,',len(passed),'successes independently replayed,',retries,'retried,',timeouts,'unresolved worker failures')
    assert test([1]*6,[0]*6)['p']==.03125 and test([1,0],[0,1])['p']==1
    assert proposal(None)==ROOTBODY and proposal('  ring')=='  '+CLOSE
    assert proposal('  intro h\n  exact h')=='  intro h\n  all_goals ('+CLOSE+')'
    assert parse(dict(raw=' plan\n  sorry',stopped=False))['status']=='prohibited'
    assert parse(dict(raw=' plan\n  trivial\n```\nmore',stopped=False))['status']=='extra_response'
    print('Accounting and parser sanity checks passed')
if __name__=='__main__':
    inputs()
    if 'inputs' not in sys.argv:results()
