"""Audit actual pilot inputs, RNG streams, conditional top-p and Lean verdicts."""
from analyze import *
from scipy.stats import kstest
from itertools import combinations

def rng(seed,n):return np.random.Generator(np.random.PCG64(seed)).random(n)
def checks(m):
    base=out/m; env=read(base/'env.json')
    assert env['protocol']==sha((out/'protocol.json').read_text())
    assert env['code']==sha((out/'sample_gpu.py').read_text())
    assert env['tokenizer']==read(out/'digests.json')[m+'/tokenizer.json']
    eos=env['eos'];seqs=defaultdict(list);streams=set()
    batches={f.stem[6:]:read(f) for f in base.glob('batch-*.json')}
    counts=Counter(); inputs=0; unique=set()
    for row in plan['cohort']:
        pid=row['problem_id']; prompt=env['prompts'][pid]
        for t,end in stages.items():
            for j in ('ABST' if t in cuts else 'AB'):
                try:r=rec(m,pid,j,t)
                except FileNotFoundError:continue
                key=j+str(t); tok=r['tokens']
                assert r['key']==key and r['pid']==pid
                prefix=[] if t==0 else rec(m,pid,'B' if j=='B' else 'A',parent[t])['tokens']
                assert not set(tok[:-1]).intersection(eos)
                if r['absorbed']:
                    assert tok==prefix and tok[-1] in eos
                    counts['absorbed']+=1
                    continue
                assert r['input_sha']==sha(str(prompt+prefix))
                assert len(prefix)==t and tok[:t]==prefix and t<len(tok)<=end
                assert len(tok)==end or tok[-1] in eos
                assert r['seed']==plan['seeds'][m][pid][key]
                noise=rng(r['seed'],end-t)
                assert noise[0]==r['u0']
                assert tuple(noise[:8]) not in streams
                streams.add(tuple(noise[:8]))
                p=prob(r['top20'])
                u=noise[0]
                for token,weight in p.items():
                    u-=weight
                    if u<0:break
                assert tok[t]==token
                batch=batches[r['batch']]
                assert batch['group'][r['index']]==[pid,key]
                assert (r['batch'],r['index']) not in unique
                unique.add((r['batch'],r['index']))
                counts['segments']+=1;counts['generated']+=len(tok)-t
                inputs+=t+len(prompt)
                seqs[t].append((pid,j,r,noise,p))
    assert len(streams)==counts['segments']
    if '--partial' not in sys.argv:
        assert counts['segments']+counts['absorbed']==800
        assert len(unique)==sum(x['b'] for x in batches.values())
        assert counts['generated']==sum(x['generated'] for x in batches.values())
        assert inputs==sum(x['input_tokens'] for x in batches.values())
    print(m,counts)
    stats=[]; ctrl=[]
    for t in [0,*cuts]:
        groups=defaultdict(dict)
        for pid,j,r,noise,p in seqs[t]:groups[pid][j]=(r,noise,p)
        arms='AB' if t==0 else 'AST'
        g=[d for d in groups.values() if all(a in d for a in arms)]
        if not g:continue
        correlations=[];dists=[];mismatch=exact=0
        for i,j in combinations(arms,2):
            # Fixed 128 uniforms per preexisting prefix, irrespective of EOS.
            u=np.concatenate([d[i][1][:128] for d in g])
            v=np.concatenate([d[j][1][:128] for d in g])
            correlations.append(float(pearsonr(u,v).statistic))
            for d in g:
                assert d[i][0]['input_sha']==d[j][0]['input_sha']
                mismatch+=d[i][0]['top20']!=d[j][0]['top20']
                exact+=d[i][0]['tokens']==d[j][0]['tokens']
                dists.append(tv(d[i][2],d[j][2]))
        # One prechosen pair per prefix for the collision diagnostic.
        observed=expected=var=0
        for d in g:
            x,y=arms[:2]
            p,q=d[x][2],d[y][2]
            rate=sum(a*q.get(k,0.) for k,a in p.items())
            observed+=int(d[x][0]['tokens'][t]==d[y][0]['tokens'][t])
            expected+=rate;var+=rate*(1-rate)
        stats.append(dict(model=m,cut=t,prefixes=len(g),pair_checks=len(dists),score_mismatches=mismatch,
            unequal_distributions=sum(x>1e-10 for x in dists),max_tv=max(dists),mean_tv=np.mean(dists),
            max_abs_uniform_r=max(map(abs,correlations)),full_pair_matches=exact,first_matches=observed,
            expected_first_matches=expected,sd=math.sqrt(max(0,var))))
        path=base/f'controls-{t}.json'
        if path.exists():
            for obj in read(path):
                a,b,c=obj['draws']
                assert a==c and obj['first'][0]==obj['first'][2]
                ctrl.append(dict(model=m,cut=t,pid=obj['pid'],same_seed_duplicate=a==c,
                    changed_seed_duplicate=a==b,stock_duplicate=a==obj['stock'][0],production_duplicate=a==obj['production'],
                    stock_tv=tv(prob(obj['first'][0]),prob(obj['ref'])),
                    production_tv=tv(prob(obj['first'][0]),prob(rec(m,obj['pid'],'A',t)['top20']))))
    for r in stats:print(r)
    for r in ctrl:print(r)
    checks=[];audit=[]
    for p in (base/'verified').glob('*.json'):
        v=read(p);q=base/'audit'/p.name;status=v['status']
        assert p.name==logfile(v['pid'],v['tokens'])
        checks.append(v)
        if q.exists():
            v2=read(q)
            assert v2['tokens']==v['tokens']
            audit.append(dict(model=m,pid=v['pid'],endpoint=p.name,status=status,recheck=v2['status'],
                same=status==v2['status'],proof_ok=status!='solved' or (v['body']==v2['body'] and v['verification']['audit']==v2['verification']['audit'])))
        elif '--partial' not in sys.argv:assert status not in ('solved','worker_limit','infrastructure_error')
    print('Lean',Counter(v['status'] for v in checks),'audits',len(audit),'changes',sum(not a['same'] for a in audit))
    profile=dict(model=m,**counts,batches=len(batches),prefill_tokens=inputs,
        padded_tokens=sum(z['b']*z['steps'] for z in batches.values()),
        prefill_s=sum(z['prefill'] for z in batches.values()),batch_decode_s=sum(z['decode'] for z in batches.values()),
        cumulative_peak_mb=max(z['peak_mb'] for z in batches.values()),
        verified=len(checks),solved=sum(v['status']=='solved' for v in checks),rechecked=len(audit),
        changed=sum(not a['same'] or not a['proof_ok'] for a in audit),worker_limit=sum(v['status']=='worker_limit' for v in checks),
        infrastructure_error=sum(v['status']=='infrastructure_error' for v in checks),
        lean_s=sum(v.get('seconds',0) for v in checks),median_s=np.median([v.get('seconds',0) for v in checks]))
    return stats,ctrl,audit,[profile]
if __name__=='__main__':
    seeds=[s for group in plan['seeds'].values() for row in group.values() for s in row.values()]
    assert len(set(seeds))==len(seeds)==1900
    res=[checks(m) for m in plan['models'] if (out/m/'env.json').exists()]
    if '--partial' not in sys.argv:
        assert len(res)==2
        for f,collection in zip(['sampler','controls','audit','profile'],zip(*res)):
            write(f+'.csv',sum(collection,[]))
