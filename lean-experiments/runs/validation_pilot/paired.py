"""Additional paired diagnostics using A and B only. Changes of cut vs terminal horizon."""
from analyze import *
from scipy.stats import binomtest
def endpoint(m,pid,a,t):
    r=rec(m,pid,a,parent[t])
    v=read(out/m/'verified'/logfile(pid,r['tokens']))
    assert v['tokens']==r['tokens']
    return int(v['status']=='solved')
def compare():
    allrows=list(csv.DictReader((out/'theorems.csv').open()))
    cross=[]; cost=[]; paths=[]; policies=[]
    for m in plan['models']:
        eos=read(out/m/'env.json')['eos']
        for t in cuts:
            agg=Counter()
            per=Counter()
            rcounts=Counter()
            env=read(out/m/'env.json')
            for a in allrows:
                if a['model']!=m or int(a['cut'])!=t:continue
                pid=a['pid']
                y=endpoint(m,pid,'A',1536)
                b=endpoint(m,pid,'B',1536)
                ck=rec(m,pid,'A',parent[t])
                live=int(ck['tokens'][-1] not in eos)
                first=endpoint(m,pid,'A',t)
                assert live==int(a['live'])
                agg.update(dict(live=live,failed_1536=1-y,eligible_1536=live*(1-y),
                    live_successes=live*y,both_fail_live=live*(1-y)*(1-b),intermediate_solved_live=live*first,
                    lost_intermediate_success=live*first*(1-y)))
                keys={k:rec(m,pid,k,t) for k in 'ABST'}
                def charges(route):
                    segments=[keys[j] for j in route]
                    costs=sum(1 if ch in 'AB' else .5 for ch in route)
                    tails=sum(len(keys[j]['tokens'])-(0 if j in 'AB' else len(ck['tokens'])) for j in route)
                    # Reconstruct production charges when every full arm is rebuilt at each segment.
                    prefill=checks=0;elapsed=0.
                    unique=set()
                    for arm in route:
                        key=keys[arm]; tok=key['tokens']
                        if arm in 'AB':
                            work=[rec(m,pid,arm,j) for j in stages if j<=t]
                        else:work=[key]
                        for seg in work:
                            if seg['absorbed']:continue
                            start=int(seg['key'][1:])
                            prefill+=len(env['prompts'][pid])+start
                        dest=logfile(pid,tok)
                        if dest not in unique:
                            unique.add(dest)
                            info=read(out/m/'verified'/dest)
                            checks+=int('verification' in info or info['status'] in ('worker_limit','infrastructure_error'))
                            elapsed+=info.get('seconds',0.)
                    return dict(cap=costs,decode=tails,prefill=prefill,checks=checks,check_s=elapsed)
                rcounts['first']+=int(a['a'])
                rcounts['restart']+=int(a['fresh_win'])
                rcounts['recovery_live']+=int(a['fresh_win'])*live
                rcounts['both']+=int(a['suffix_win'])*int(a['fresh_win'])
                rcounts['reuse']+=int(a['suffix_win'])
                rcounts['eligible']+=int(a['eligible'])
                rcounts['restart_only']+=live*int(a['restart_only'])
                rcounts['reuse_only']+=int(a['exclusive'])
                rcounts['low']+=live*int(a['min_delta'])
                rcounts['high']+=live*int(a['max_delta'])
                rcounts['sibling_advantage']+=live*int(a['suffix_win'])
                rcounts['unknown']+=int(a['missing'])
                route=a['route']
                s='A' if int(a['a']) else ('AB' if int(a['b']) else ('ABS' if int(a['s']) else 'ABST'))
                stages_to_price={'audit':route,'full':'ABST','staged':s,'restart':'A' if int(a['a']) else 'AB',
                    'reuse':'A' if int(a['a']) or not live else ('AS' if int(a['s']) else 'AST')}
                stages_to_price['fallback']=stages_to_price['reuse'] if live else stages_to_price['restart']
                for tag,path in stages_to_price.items():
                    val=charges(path)
                    if tag=='audit':
                        assert val['decode']==int(a['tokens']) and val['cap']==float(a['charges'])
                    per.update({tag+'_'+k:v for k,v in val.items()})
                paths.append(dict(model=m,cut=t,pid=pid,route=route,a=a['a'],b=a['b'],s=a['s'],t=a['t'],hit=a['hit'],
                               terminal_by_cut=1-live,full_failure=1-y))
            cross.append(dict(model=m,cut=t,**agg))
            d=rcounts
            nr=d['restart_only']; ns=d['reuse_only']
            total=d['first']+d['restart']
            policies.append(dict(model=m,cut=t,eligible=d['eligible'],original=d['first'],recovered_by_restart=d['restart'],
              live_recovered_by_restart=d['recovery_live'],live_recovered_by_reuse=d['reuse'],both=d['both'],
              restart_only_live=nr,reuse_only_live=ns,solved_restart=total,solved_fallback=total+ns-nr,
              lower_delta=d['low'],higher_delta=d['high'],paired_p=binomtest(ns,nr+ns).pvalue if nr+ns else 1,
              unresolved=d['unknown']))
            for tag in stages_to_price:
                cost.append(dict(model=m,cut=t,policy=tag,**{k:per[tag+'_'+k]/50 for k in ('cap','decode','prefill','checks','check_s')}))
    write('fallback.csv',policies);write('constant_horizon.csv',cross);write('costs.csv',cost);write('paths.csv',paths)
if __name__=='__main__':compare()
