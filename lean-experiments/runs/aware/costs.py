"""Charge an attempt slot even if the model's text is rejected before elaboration.
Counts exclude independent audits and do not assume equal wall time across policies."""
from score import *

def policies():
    samples=[record(r) for r in fresh()]
    out=[]
    for m in arms:
        for t in [128,256]:
            g=[r for r in samples if r['model']==m and r['cap']==t]
            for mode in ['raw','root_only','root_first_raw','raw_then_root','raw_then_prefix','root_first_both']:
                n=len(g)
                p=o=c=h=a=0
                for r in g:
                    if mode=='raw':win,slots,sec=r['raw'],1,r['raw_s']
                    if mode=='root_only':win,slots,sec=r['root'],1,r['root_s']
                    if mode=='root_first_raw':win,slots,sec=r['root_control'],r['root_first_calls'],r['root_first_s']
                    if mode=='raw_then_root':win,slots,sec=r['root_control'],r['prefix_calls'],r['root_control_s']
                    if mode=='raw_then_prefix':win,slots,sec=r['prefix'],r['prefix_calls'],r['prefix_s']
                    if mode=='root_first_both':
                        win=r['possible'];slots=1+(1-r['root'])*r['prefix_calls']
                        sec=r['root_s']+(1-r['root'])*r['prefix_s']
                    if mode!='root_only' and not (mode.startswith('root_first') and r['root']):
                        p+=r['prompt'];o+=r['n']
                    c+=slots;h+=sec;a+=win
                out.append(dict(model=m,t=t,mode=mode,n=n,wins=a,prompt=p,generated=o,slots=c,verification_seconds=h,
                      prompt_per_solve=p/a if a else None,generated_per_solve=o/a if a else None,slots_per_solve=c/a if a else None))
    export('costs',out)

def support():
    # Same-stream comparisons condition on the specific observed continuation.
    import csv
    mm={(r['origin'],r['model'],r['pid'],int(r['idx']),int(r['cap'])):int(r['distinct']) for r in csv.DictReader(open(D/'mechanism.csv'))}
    out=[]
    for org,stream,k in [('fresh',fresh(),256),('archive',archived(),1536)]:
        z=[record(r) for r in stream]
        idx={(r['model'],r['pid'],r['idx'],r['cap']):r for r in z}
        for m,t in sorted({(r['model'],r['cap']) for r in z}):
            g=[r for r in z if r['model']==m and r['cap']==t]
            extra=[];new=[];durable=[];wins=[]
            for r in g:
                j,p=r['idx'],r['pid']
                if mm[org,m,p,j,t]:
                    extra.append(p)
                    if not idx[m,p,j,k]['raw']:
                        new.append(p)
                        if org=='archive' and not idx[m,p,1-j,k]['raw']:durable.append(p)
                wins.append(max(r['prefix'],idx[m,p,j,k]['raw'],r['root']))
            out.append(dict(origin=org,model=m,t=t,max_cap=k,streams=len(g),strict=len(extra),
                   problems=len(set(extra)),missed_at_max=len(new),problems_missed_at_max=len(set(new)),
                   problems_missed_both_max=len(set(durable)) if org=='archive' else None,
                   root_or_prefix_or_max=sum(wins)))
    export('support',out)
if __name__=='__main__':policies();support()
