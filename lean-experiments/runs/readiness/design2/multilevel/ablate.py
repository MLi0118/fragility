"""Separate the contribution of partial audits from the choice of critical region."""
from train import jobs
from engine import *
from verify import check, F
def compare(i):
    d=json.loads(Path(f'plan{i}.json').read_text())
    name,B=jobs[i]
    n,K,L=d['n'],d['K'],d['L']
    a=trials(name,n,B,K,L,11927709+i*60000+40101,24000)
    rule,_=lp(n,B,a,full_only=True)
    assert all(m==int(s) or m==0 for s,v in rule.items() for _,m,c,p in v)
    df=dict(d,rule=rule)
    raw=json.dumps(df,indent=1)
    bound,_,_=check(json.loads(raw,parse_float=F))
    Path(f'full{i}.json').write_text(raw)
    v=trials(name,n,B,K,L,81982711+i,30000)
    partial=evaluate(v,B,d['rule'])
    full=evaluate(v,B,rule)
    diff=partial-full
    j=int(binom.ppf(.05,n,.04))
    f=(.05-binom.cdf(j-1,n,.04))/binom.pmf(j,n,.04)
    t=v[:,0]-v[:,-1]
    basic=(v[:,2]<=2*B)*((t<j)+f*(t==j))
    sub=sum(((v[:,0]==int(s))&(v[:,2]<=2*B)).mean()*sum(p for _,m,c,p in actions if 0<m<int(s)) for s,actions in d['rule'].items())
    return dict(i=i,name=name,B=B,n=n,K=K,L=L,basic=basic.mean(),full=full.mean(),partial=partial.mean(),diff=diff.mean(),se=diff.std()/np.sqrt(len(v)),used=sub,bound=bound)
if __name__=='__main__':
    rows=[]
    for i in range(10):
        rows.append(compare(i))
        print(rows[-1],flush=True)
    save('ablation.csv',rows)
