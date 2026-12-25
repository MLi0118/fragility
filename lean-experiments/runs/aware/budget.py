"""Cost accounting for a random order of two short samples or one long sample.
One root check per theorem when scheduled, with a deterministic bypass on success."""
from score import *

@lru_cache(None)
def prefill(m,p,j):
    if m=='3c':
        x=read(R/'phase3c/raw'/f'{p}.json')
    else:
        x=read(R/'phase4'/m/'raw'/p/('ab'[j]+'.json'))
    return x['prompt_tokens']

def summarize():
    z=[record(r) for r in archived()]
    idx={(r['model'],r['pid'],r['idx'],r['cap']):r for r in z}
    out=[];tests=[]
    for m,t in sorted({(r['model'],r['cap']) for r in z}):
        group=[r for r in z if r['model']==m and r['cap']==t]
        if (m,group[0]['pid'],0,t*2) in idx:
            pids=sorted({r['pid'] for r in group})
            for base in ('prefix','possible'):
                a=[max(idx[m,p,i,t][base] for i in [0,1]) for p in pids]
                b=[sum(idx[m,p,i,t*2]['root_control'] for i in [0,1])/2 for p in pids]
                tests.append(dict(model=m,cap=t,policy=base,**test(a,b)))
        for mode in ('one','one_root','two','two_root','two_prefix','two_both','long','long_root'):
            if mode.startswith('long') and (m,group[0]['pid'],0,t*2) not in idx:continue
            prompt=generated=calls=solves=0
            for r in group:
                pid=r['pid'];i=r['idx']
                root=mode.endswith(('root','both'))
                assisted=mode.endswith(('prefix','both'))
                if root:
                    calls+=1
                    if r['root']:
                        solves+=1
                        continue
                for j in ([i,1-i] if mode.startswith('two') else [i]):
                    h=idx[m,pid,j,2*t if mode.startswith('long') else t]
                    generated+=h['n'];prompt+=prefill(m,pid,j)
                    calls+=h['prefix_calls'] if assisted else 1
                    if h['prefix' if assisted else 'raw']:
                        solves+=1
                        break
            n=len(group)
            out.append(dict(model=m,cap=t,mode=mode,theorems=n//2,solves=solves/2,rate=solves/n,
                prompt=prompt/n,output=generated/n,calls=calls/n,
                prompt_per_win=prompt/solves,output_per_win=generated/solves,calls_per_win=calls/solves))
    export('budget',out)
    export('against_long_root',holm(tests))
if __name__=='__main__':summarize()
