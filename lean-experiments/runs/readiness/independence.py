"""Collision checks on the first token with fixed-length reserved uniforms."""
from report import *
from scipy.stats import pearsonr
def compare(m,cases):
    for start,x,y in [(0,'A','B'),(64,'A','E'),(128,'A','S'),(128,'A','T'),(128,'S','T')]:
        observed=same=0
        probs=[]
        u=[];v=[]
        for c in cases:
            a=c['ends']['A']
            def stream(role):
                stream='R'+str(int((role=='B') ^ c['swap'])) if role in ('A','B') else role
                return np.random.Generator(np.random.PCG64(key(c['key'],stream,start))).random(64)
            u.extend(stream(x));v.extend(stream(y))
            def segment(role):return next((g for g in c['streams'][role] if g['start']==start),None)
            p,q=segment(x),segment(y)
            if p is None or q is None:
                assert p is None and q is None
                continue
            assert p['input_hash']==q['input_hash'] and p['seed']!=q['seed']
            law=first(p)
            assert law==first(q)
            probs.append(sum(w*w for w in law.values()))
            observed+=p['tokens'][0]==q['tokens'][0]
            same+=c['ends'][x]==c['ends'][y]
        r=pearsonr(u,v)
        yield dict(model=m,cut=start,pair=x+y,n=len(probs),first_match=observed,expected=sum(probs),
                   sd=math.sqrt(sum(p*(1-p) for p in probs)),whole_match=same,uniforms=len(u),r=r.statistic,p=r.pvalue)
if __name__=='__main__':
    rows=[]
    for m in ('goedel','deepseek'):
        cases=sum((read(HERE/f'{m}-{j}-full.json')['cases'] for j in (0,12)),[])
        rows.extend(compare(m,cases))
    save('independence.csv',rows)
