"""Fail-closed record checks at batch boundaries. Never call the model."""
from setup_dev import digest
from fixed import SLOTS,ENDS,uniforms
from live import stream
import math

def guard(cpu,cases):
    first={}
    seeds=set()
    traces={}
    for c in cases:
        prompt=c['prompt']
        assert len(prompt)<=512 and prompt==cpu.ids(cpu.prompt(c['row']['statement']))
        assert len(set(c['route']))==len(c['route'])<=4
        for arm in c['route']:
            pos=0 if arm in 'AB' else (64 if arm=='E' else 128)
            tokens=c['ends']['A'][:pos] if pos else []
            for seg in c['streams'][arm]:
                assert seg['start']==pos==len(tokens) and not set(tokens).intersection(cpu.eos)
                assert 0<=seg['slot']<SLOTS
                h=digest(str(prompt+tokens).encode())
                assert h==seg['input_hash']
                s=stream(c,arm,pos)
                assert s==seg['seed'] and s not in seeds
                seeds.add(s)
                ids,logits=seg['top20']
                assert len(set(ids))==len(ids)==len(logits)==20
                assert all(math.isfinite(a) for a in logits) and sorted(logits,reverse=True)==logits
                assert first.setdefault(h,seg['top20'])==seg['top20']
                mass=[math.exp((a-logits[0])/.7) for a in logits]
                j=next(k for k in range(1,21) if sum(mass[:k])>=.95*sum(mass))
                threshold=uniforms(s,1)[0]*sum(mass[:j])
                picked=next(k for k in range(j) if sum(mass[:k+1])>threshold)
                assert ids[picked]==seg['tokens'][0]
                tokens.extend(seg['tokens'])
                pos=ENDS[pos]
                assert tokens and len(tokens)<=pos and (len(tokens)==pos or tokens[-1] in cpu.eos)
                assert traces.setdefault((h,tuple(seg['tokens'])),seg['trace'])==seg['trace']
            assert tokens==c['ends'][arm] and len(tokens)<=256
            assert (len(tokens)==256 or tokens[-1] in cpu.eos) and not set(tokens[:-1]).intersection(cpu.eos)
            v=c['outcomes'][arm]
            if v.get('absorbed'):
                assert arm in 'ST' and not c['streams'][arm] and tokens==c['ends']['A']
                assert v['status']==c['outcomes']['A']['status']
            elif v['status']!='unknown':
                assert v['status']==v['first']['status']
                if v['status']=='solved':
                    assert v['second']['status']=='solved'
                    assert v['first']['body']==v['second']['body']
                    assert v['first']['verification']['audit']==v['second']['verification']['audit']
                    assert c['row']['problem_id'] in v['first']['verification']['audit'][0]['data']
    return len(seeds)
