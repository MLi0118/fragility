"""Independent follow-up accounting and secondary comparisons."""
from protocol import *
from inspect_runs import audit,past,choices
from intervals import independent,bound
from scores import multi
from controls import ticket_chance,simulation_ci
import numpy as np,csv
from math import ceil
from functools import lru_cache
def seen_before():
    seen=past()
    for tag in SET:
        for path in sorted((D/tag).glob('raw-*.json')):
            for c in read(path)['cases']:
                for u in [c]+([c['fourth']] if 'fourth' in c else []):
                    for stream in u['streams'].values():
                        for z in stream:
                            assert z['seed'] not in seen
                            seen.add(z['seed'])
    assert len(seen)==read(D/'gm-accounting.json')['cumulative']
    return seen
def check(data,orig,tasks,starts):
    root=D/'sd';p=read(root/'schedule.json');tickets=read(root/'tickets.json')
    obs=read(D/'sd-results.json');auditrows=list(csv.DictReader((D/'sd-results.csv').open()))
    akeys=[(8,False),(8,True),(16,False),(16,True)]
    y={key:[] for key in akeys};cnt=Counter();pairs=[];expected={k:[] for k in ['gate','complete','replay']}
    low=[Counter() for _ in range(3)]
    assert tasks['screen']==list(range(4800)) and len(auditrows)==4800
    for i in range(4800):
        d=data[i];s=d[-1];seq=orig[i]['ends']['A']
        cnt['terminal64']+=int(len(seq)<=64);cnt['terminal128']+=int(len(seq)<=128)
        cnt['original_success']+=int(s['A']==0)
        js={sum(v) for v in itertools.product(*map(choices,s.values()))} if len(seq)>128 else {4*x for x in choices(s['A'])}
        def val(a):return d.get(0,{}).get(a,-1)
        need=len(seq)>64 and max(js)>0
        if need:
            expected['gate'].append([i,0])
            first='B' if js&{1,2,3} else 'E'
            both=val(first)!=(0 if first=='B' else 1)
            if both:expected['complete'].append([i,0])
            assert list(d[0])==([first,'E' if first=='B' else 'B'] if both else [first])
        else:assert 0 not in d
        trigger=[(j,e,b) for j,e,b in itertools.product(js,choices(val('E')),choices(val('B'))) if need and b and j and (j<4 or e==0)]
        if trigger:
            expected['replay']+=[[i,t] for t in range(1,17)]
            assert sorted(d)==list(range(-1,17))
            cnt['mixed_possible' if js&{1,2,3} else 'early_only']+=1
            if all(v>=0 for r in d.values() for v in r.values()):
                pairs.append([[(d[t][a],starts.get((i,t,a),0)) for t in range(1,17) for a in arms] for arms in ['B','ST','E']])
        else:assert max(d)<=0
        for t in (8,16):
            def counts(arms):
                v={0}
                for u in range(1,t+1):
                    for a in arms:v={v0+r for v0 in v for r in choices(d[u][a])}
                return v
            cells=set()
            if trigger:
                for (j,e,b),f,x,z in itertools.product(trigger,counts('B'),counts('ST') if len(seq)>128 else [2*t],counts('E')):
                    cells.add((f+1,x+j,z+e))
            assert len(cells)>0 if trigger else not cells
            tab=table(t)
            top=max((tab[(k*(2*t+5)+h)*(t+2)+l] for k,h,l in cells),default=0)
            assert int(auditrows[i]['y'+str(t)])==top
            assert int(auditrows[i]['p'+str(t)])==(0,9,20)[(2*top+10**8-1-tickets[i])//10**8]
            y[t,False].append(top/10**8)
            y[t,True].append(ceil(max((multi(k,h,l,t)*10**8 for k,h,l in cells),default=0))/10**8)
            if t==16:
                off=not trigger or len(trigger)<len(js)*len(choices(val('E')))*len(choices(val('B')))
                for gap in range(3):
                    w=min([independent(t,k,h,l,True,F(gap,8)) for k,h,l in cells]+([F(0)] if off else []))
                    low[gap][w]+=1
                    if gap==0:assert float(w)==float(auditrows[i]['l16'])
    for name,items in expected.items():
        random.Random(key(p['master'],'order',int(name=='replay'))).shuffle(items)
        assert tasks[name]==items
    # All possible count cells checked separately for the minimum return of each bet.
    down=[-min(independent(16,k,h,l,True,F(g,8)) for k,h,l in np.ndindex(18,37,18)) for g in range(3)]
    assert bound(low,down,80,True)==obs['lower']['lower_pp']
    rng=np.random.default_rng(12003);details={}
    for t,closed in akeys:
        z=np.array(y[t,closed]);d=obs[str(t)]
        pp=(240*z.mean()+2*.158954)*100/242
        price=int(sum((0,9,20)[(2*round(value*1e8)+10**8-1-tick)//10**8] for value,tick in zip(z,tickets)))
        if not closed:assert abs(pp-d['proxy_pp'])<1e-9 and price==d['points']
        details[str(t)+('-closed' if closed else '-fitted')]=dict(price=price,proxy_pp=pp,ticket_pass=ticket_chance(z,d['cut']))
    for t,c0,t1,c1 in [(16,False,8,False),(16,False,16,True),(8,False,8,True)]:
        diff=(np.array(y[t,c0])-np.array(y[t1,c1]))*100*240/242
        details[str((t,c0,t1,c1))]=dict(mean_pp=diff.mean(),boot95=simulation_ci(diff,rng))
    print(details);save(D/'sd-controls.json',details)
    return cnt,pairs
@lru_cache(None)
def table(t):return read(D/('depth16.json' if t==16 else 'sliced-4.json'))['scores']
if __name__=='__main__':
    assert sha(D/'strata-lock.json')=='7ae6748c04788f6b498850279d6dd61807e71d91831799b4250e92576ee52f8c'
    audit('sd',seen_before(),'partial' in sys.argv)
