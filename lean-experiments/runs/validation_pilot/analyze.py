"""Reconstruct fixed-cut trials. Partial mode for internal progress only."""
import sys,hashlib,json,csv,math
from pathlib import Path
import numpy as np
from collections import Counter,defaultdict
from itertools import product
from scipy.stats import beta,binomtest,pearsonr
from functools import lru_cache
out=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
def sha(x):return hashlib.sha256(x.encode()).hexdigest()
def write(f,rows):
    with (out/f).open('w',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
plan=read(out/'protocol.json')
stages={0:128,128:256,256:512,512:768,768:1536}
parent={end:start for start,end in stages.items()}
cuts=(128,256,768)
@lru_cache(None)
def rec(m,pid,a,t):return read(out/m/'raw'/(pid+'-'+a+str(t)+'.json'))
def logfile(pid,tokens):return pid+'-'+sha(str(tokens))[:24]+'.json'
def prob(top):
    ids,logits=top
    assert max(logits)==logits[0] and len(set(ids))==len(ids)==20
    p=[math.exp((x-logits[0])/.7) for x in logits]
    for i in range(1,21):
        if sum(p[:i])>=.95*sum(p):break
    return {k:x/sum(p[:i]) for k,x in zip(ids,p[:i])}
def tv(p,q):return .5*sum(abs(p.get(j,0)-q.get(j,0)) for j in set(p)|set(q))
def action(a,b,s,t,coin):
    # arguments are binary success indicators. Independently randomize on the split.
    if a and s:return 0,'AS'
    if not a and not s:
        return (int(not b),'ASTB') if t else (0,'AST')
    if b:return 0,'ASB'
    if coin:return 1,'ASB'
    return int(not t),'ASBT'
def validate():
    for x,q in product([0,.1,.25,.5,.79,1],repeat=2):
        p=c=0
        for a,b,s,t,coin in product([0,1],repeat=5):
            w=math.prod(1-v if y else v for y,v in zip((a,b,s,t,coin),(x,q,x,x,.25)))
            h,seq=action(a,b,s,t,coin)
            assert len(set(seq))==len(seq)<=4
            p+=w*h
            c+=w*sum(1 if ch in 'AB' else .5 for ch in seq)
        assert abs(p-1.5*q*x*(1-x*x))<1e-12
        assert abs(c-(1.5*(1-x)**2+2*x**3+2.5*(2-q/2)*x*(1-x)+3*(x*x*(1-x)+q/2*x*(1-x))))<1e-12
def rating(m,pid,t):
    arms={a:rec(m,pid,a,t) for a in 'ABST'}
    ck=rec(m,pid,'A',parent[t])
    def check(r):
        v=read(out/m/'verified'/logfile(pid,r['tokens']))
        assert v['tokens']==r['tokens']
        return v
    vs={a:check(r) for a,r in arms.items()}
    a,b,s,u=[int(v['status']=='solved') for v in vs.values()]
    live=int(not arms['A']['absorbed'])
    assert all(live==int(not arms[j]['absorbed']) for j in 'ST')
    if not live:assert a==s==u
    lengths={j:len(r['tokens'])-(0 if j in 'AB' else len(ck['tokens'])) for j,r in arms.items()}
    coin=int(np.random.Generator(np.random.PCG64(plan['seeds'][m][pid]['coin'+str(t)])).random()<.75)
    hit,route=action(a,b,s,u,coin)
    flags=[v['status'] in ('worker_limit','infrastructure_error') for v in vs.values()]
    options=[]
    for p in product(*[[0,1] if flag else [v] for v,flag in zip((a,b,s,u),flags)]):
        if not live and len(set([p[0],p[2],p[3]]))!=1:continue
        if any(arms[j]['tokens']==arms[k]['tokens'] and y!=z for j,y in zip(arms,p) for k,z in zip(arms,p)):continue
        options.append((action(*p,coin)[0],(1-p[0])*(1-p[1])*max(p[2:]),(1-p[0])*(max(p[2:])-p[1])))
    low=np.min(options,axis=0);hi=np.max(options,axis=0)
    return dict(model=m,pid=pid,cut=t,live=live,unsolved_live=live*int(check(ck)['status']!='solved'),eligible=live*(1-a),
        a=a,b=b,s=s,t=u,also_restart_failed=live*(1-a)*(1-b),fresh_win=(1-a)*b,suffix_win=(1-a)*max(s,u),
        exclusive=(1-a)*(1-b)*max(s,u),restart_only=(1-a)*b*(1-max(s,u)),hit=hit,coin=coin,route=route,
        charges=sum(1 if j in 'AB' else .5 for j in route),calls=len(route),
        tokens=sum(lengths[j] for j in route),block_tokens=sum(lengths.values()),
        restart_tokens=(1-a)*lengths['B'],suffix_tokens=(1-a)*(lengths['S']+(1-s)*lengths['T']),
        missing=int(any(flags)),min_hit=low[0],max_hit=hi[0],min_exclusive=low[1],max_exclusive=hi[1],min_delta=low[2],max_delta=hi[2],
        **{j+'_status':vs[j]['status'] for j in vs})
def summarize(rows):
    n=len(rows)
    def total(k):return sum(r[k] for r in rows)
    p=total('hit')
    lo=total('exclusive');hi=total('restart_only')
    return dict(model=rows[0]['model'],cut=rows[0]['cut'],N=n,
        **{k:total(k) for k in ['live','unsolved_live','eligible','a','b','s','t','also_restart_failed','fresh_win','suffix_win','exclusive','restart_only','hit','missing','min_hit','max_hit','min_exclusive','max_exclusive','min_delta','max_delta']},
        restart_coverage=(total('a')+total('fresh_win'))/n,suffix_coverage=(total('a')+total('suffix_win'))/n,
        paired_delta=(lo-hi)/n,paired_p=binomtest(lo,lo+hi).pvalue if lo+hi else 1.,
        illustrative_pi_upper=(2/3)*(beta.isf(.05,p+1,n-p) if p<n else 1),
        **{k:total(k)/n for k in ['charges','calls','tokens','block_tokens','restart_tokens','suffix_tokens']})
def report():
    validate()
    data=[];agg=[]
    for m in plan['models']:
        for t in cuts:
            rows=[]
            for row in plan['cohort']:
                try:r=rating(m,row['problem_id'],t)
                except FileNotFoundError:continue
                rows.append(r)
            if rows:
                z=summarize(rows);agg.append(z);data+=rows
                print(m,t,len(rows),{k:z[k] for k in ('live','eligible','a','fresh_win','suffix_win','exclusive','hit','missing')})
    if len(data)==300:
        write('theorems.csv',data)
        write('summary.csv',agg)
    elif '--partial' not in sys.argv:raise RuntimeError('unfinished jobs')
if __name__=='__main__':report()
