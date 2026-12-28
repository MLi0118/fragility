"""Exploratory policy, score, depth, budget and ticket controls. Never replaces report.py."""
from protocol import *
from report import records
from compare import dynamic
from scores import multi
from theory import score,power
from calibrate import critical,numeric
from scipy.stats import beta,binom
from scipy.optimize import brentq
import numpy as np,csv,math
from functools import lru_cache
from math import ceil
multi=lru_cache(None)(multi)
def simulation_ci(x,rng,reps=5000):
    a=np.array(x,float)
    dist=np.concatenate([a[rng.integers(0,len(a),(100,len(a)))].mean(1) for _ in range(reps//100)])
    return [float(t) for t in np.percentile(dist,[2.5,97.5],axis=0)]
def early_cost(state,b,e,tape):
    s,l,m=state
    # When gate can only be all failures, check early first, then fresh if needed.
    if not l or all(v==0 for v in s):return 0,0,0
    mixed=m and any(j in (1,2,3) for j in rangeof(s))
    if mixed:return 1+.75*int(bool(tape)),int(bool(tape)),1
    if s[0]==0:return 0,0,0
    return .75+int(e!=1),0,0
def unknown(x):return -1 if x is None else x
def adaptive(s,b,tape,coin):
    four=list(map(unknown,s))
    hit,paid=dynamic(dict(ends=four,b=unknown(b),k=-1 if min(four)<0 else sum(four),coin=coin))
    if hit!=1:return int(hit!=0),paid/2
    lead=1
    assert len(tape)==8
    for r in tape:
        q,x,y=[r[a] for a in 'BST']
        paid+=3+int(x!=0)
        if q is None or (None in (x,y) and 0 not in (x,y)):break
        lead+=q-int(x==y==1)
        if not lead:break
    return int(lead!=0),paid/2
def direct(state,b,e):
    (a,s,t,_),live,mid=state
    # Each column is a potential success or a paired difference.
    def options(x):return [0,1] if x is None else [x]
    rows=[]
    for f,x,y,r,v in itertools.product(*map(options,[a,s,t,b,e])):
        bw=1-f*r;mw=1-f*(x*y if mid else r);ew=1-f*(v if live else r)
        rows.append([1-f,bw,mw,ew,mw-bw,ew-bw])
    return np.array([np.min(rows,axis=0),np.max(rows,axis=0)])
def props(c):
    x=c['ends']['A']
    ans=[len(c['prompt']),len(x),len(set(x))/len(x),max(Counter(x).values())/len(x),len(set(zip(x,x[1:])))/len(x)]
    for j in range(3):
        if j>=len(c['streams']['A']):ans.extend([0.]*3);continue
        seg=c['streams']['A'][j]
        ids,z=seg['top20'];prob=np.exp((np.array(z)-z[0])/.7);prob/=prob.sum()
        ans.extend([prob[0],-(prob*np.log(np.maximum(prob,1e-300))).sum(),prob[ids.index(seg['tokens'][0])]])
    return ans
def policies(data,tag,rng):
    x=np.array([props(c) for c in data],float)
    cl=np.array([key('template-split-v1',c['row']['template_sha'])%5 for c in data])
    out=np.array([direct(*c['control']) for c in data])
    y=out[:,:,4:];known=(y[:,0]==y[:,1])
    eligible=np.array([[state[2],state[1]] for state,b,e in (c['control'] for c in data)])
    fail=np.array([c['control'][0][0][0]==1 for c in data])
    pred=np.zeros_like(known,float)
    for fold in range(5):
        for arm in range(2):
            tr=(cl!=fold)&fail&eligible[:,arm]&known[:,arm];te=(cl==fold)&eligible[:,arm]
            if not tr.any():continue
            z=(x-x[tr].mean(0))/np.maximum(x[tr].std(0),1e-6)
            z=np.column_stack([np.ones(len(x)),np.clip(z,-5,5)])
            co=np.linalg.solve(z[tr].T@z[tr]+np.diag([0]+[100]*(z.shape[1]-1)),z[tr].T@y[tr,0,arm])
            pred[te,arm]=z[te]@co
    choice=np.column_stack([np.zeros(len(x)),pred]).argmax(1)
    gains=np.column_stack([np.zeros(len(x)),y[:,0]])[np.arange(len(x)),choice]
    high=np.column_stack([np.zeros(len(x)),y[:,1]])[np.arange(len(x)),choice]
    low=out[:,0]*100;hi=out[:,1]*100
    stats={k:dict(range_pp=[float(a.mean()),float(b.mean())],lower_boot95=simulation_ci(a,rng),upper_boot95=simulation_ci(b,rng))
           for k,a,b in zip(['original','restart','mid','early','mid_gain','early_gain','ridge_gain'],[*low.T,gains*100],[*hi.T,high*100])}
    stats['ridge_choices_on_known_failures']=np.bincount(choice[fail],minlength=3).tolist()
    stats['fold_sizes']=np.bincount(cl,minlength=5).tolist()
    with (D/(tag+'-paired.csv')).open('w') as f:
        w=csv.writer(f);w.writerow(['i','fold','chosen','gain_lo','gain_hi','mid_lo','mid_hi','early_lo','early_hi'])
        for i in range(len(x)):w.writerow([i,cl[i],choice[i],gains[i],high[i],*y[i,:,0],*y[i,:,1]])
    return stats
def ticket_chance(u,cut):
    d=np.ones(1)
    for z in u[u>0]:
        w=np.zeros(21)
        w[0]=max(0,1-2*z);w[20]=max(0,2*z-1);w[9]=1-w[0]-w[20]
        d=np.convolve(d,w)[:cut+1]
    return min(1.,float(d.sum()))
def endpoint(n,stat,scale,den):
    return brentq(lambda p:numeric(n,stat,p)-1/den,1e-10,.5)*100/scale
def analyze(tag):
    rng=np.random.default_rng(1461)
    p=verify(tag);n=p['n'];root=D/tag
    data=[c for j in range(n//12) for c in read(root/f'raw-{j:04}.json')['cases']]
    tix=read(root/'tickets.json');results=read(D/(tag+'-results.json'))
    tabs={f.stem:read(f)['scores'] for f in [D/'sliced-2.json',D/'sliced-6.json',*sorted(D.glob('joint-*.json'))]}
    alt=['closed','wide','wide_charge_all','mid','mid_closed','adaptive','depth0','depth2','depth4',*tabs]
    ys={k:[] for k in alt};costs={k:[] for k in alt};price={k:0 for k in alt}
    flags=Counter()
    for i,(state,b,e,tape) in enumerate(records(tag)):
        s,l,m=state;data[i]['control']=(state,b,e)
        cells=attainable(*state,b,e,tape);val=values(cells)
        uncertain=None in s or (bool(requests(*state)) and b is None) or ('E' in requests(*state) and e is None) or any(None in r.values() for r in tape)
        base_cost,mid_trigger,mid_ref=early_cost(state,b,e,tape)
        flags['mid_ref']+=mid_ref;flags['mid_trigger']+=mid_trigger
        flags['early_only']+=int(bool(tape))-mid_trigger
        flags['early_only_terminal128']+=int(bool(tape) and not m)
        flags['uncertain']+=int(uncertain)
        flags['uncertain_nonzero']+=int(uncertain and val['wide']>0)
        # All unknown paths in the adaptive comparator are charged as retained.
        hit,cost=adaptive(s,b,tape,data[i]['fair'])
        for a in alt:
            mid=a in ['mid','mid_closed','adaptive']
            scale=10**7 if mid else 10**8
            allowance=2.5+(mid_ref+16*mid_trigger if mid else base_cost+22*int(bool(tape)))
            if a=='adaptive':value=scale*hit;allowance=cost
            elif a=='mid_closed':value=ceil(scale*max((score(8,k,h) for j,k,h,r in cells if j<4),default=0))
            elif a=='mid':value=val['mid']
            elif a=='wide':value=val['wide']
            elif a=='wide_charge_all':value=scale if uncertain else val['wide']
            elif a=='closed':value=ceil(scale*max((multi(k,h,r) for j,k,h,r in cells),default=0))
            elif a.startswith('depth'):
                t=int(a[5:])
                allowance=2.5+base_cost+2.75*t*int(bool(tape))
                value=0
                if tape:
                    # Take only the first t comparisons for each lower-depth closed comparator.
                    ht=[r[z] for r in tape[:t] for z in 'ST']
                    et=[r['E'] for r in tape[:t]]
                    for j in set(c[0] for c in cells):
                        for k,h,r in itertools.product(rangeof([r['B'] for r in tape[:t]]),rangeof(ht) if m else [2*t],rangeof(et+[e if j<4 else 0])):
                            value=max(value,ceil(scale*multi(k+1,h+j,r,t)))
            else:value=max((tabs[a][(k*21+h)*10+r] for j,k,h,r in cells),default=0)
            ys[a].append(value/scale);costs[a].append(allowance)
            name='mid' if mid else 'wide'
            price[a]+=20*hit if a=='adaptive' else globals()['price'](name,value,tix[i][name])
    assert flags['uncertain']==results['unresolved']
    assert all(price[a]==results[a]['points'] for a in ['wide','mid'])
    print(tag,flags,flush=True)
    summary=dict(flags=flags,policies=policies(data,tag,rng),scores={},contrasts={})
    budget=[]
    for a in alt:
        mid=a in ['mid','mid_closed','adaptive'];name='mid' if mid else 'wide'
        z=np.array(ys[a]);c=np.array(costs[a]);s=2 if mid else 1;den=denom(tag,name);cut=results[name]['cut']
        one=np.maximum(0,2*z-1);half=2*(z-one)
        is_adaptive=a=='adaptive'
        if is_adaptive:
            ub=50*beta.ppf(.95,int(z.sum())+1,n-int(z.sum()))
            chance=float(binom.cdf(int(z.sum()),n,.04)<=1/den)
        else:
            ub=endpoint(n,price[a],s,20) if a in ['closed','wide_charge_all','mid_closed'] else None
            chance=ticket_chance(z,cut)
        rec=dict(cost=float(c.sum()),proxy_pp=float(z.mean()*100/s),points=price[a],ticket_pass=chance,individual_pp=ub,
                 expected_price=float((20*one+9*half).sum()))
        summary['scores'][a]=rec
        print(a,rec,flush=True)
        # Joint resampling of costs and tickets using independent fresh draws. Abort when over budget.
        for B in [6000,12000,20000]:
            if a in ['wide_charge_all',*tabs]:continue
            nn=int(B/c.mean())
            while nn*c.mean()+2.5*np.sqrt(nn)*c.std()>B:nn-=1
            counts=Counter()
            for step in range(30):
                ix=rng.integers(0,n,(100,nn));cost=c[ix].sum(1)
                if is_adaptive:
                    success=binom.cdf(z[ix].sum(1),nn,.04)<=.05
                else:
                    crit=nominal(nn,s)
                    u=2*z[ix]-rng.random(ix.shape)
                    success=(9*(u>0)+11*(u>1)).sum(1)<=crit
                counts['pass']+=int((success&(cost<=B)).sum());counts['over']+=int((cost>B).sum())
            budget.append([a,B,nn,counts['pass']/3000,counts['over']/3000])
    for a,b in [('wide','closed'),('wide','wide_charge_all'),('mid','mid_closed'),('mid','adaptive')]:
        x,y=map(lambda k:np.array(ys[k]),(a,b))
        diff=(x-y)*(100 if a=='wide' else 50)
        pp=lambda u:18*u+2*np.maximum(0,2*u-1)
        price_diff=pp(x)-pp(y)
        summary['contrasts'][a+' minus '+b]=dict(pp=float(diff.mean()),boot95=simulation_ci(diff,rng),price_change=float(price_diff.sum()),price_boot95=simulation_ci(price_diff*n,rng),raises=int((x>y).sum()),lowers=int((x<y).sum()))
    print(summary['contrasts']);print(summary['policies'])
    save(D/(tag+'-controls.json'),summary)
    with (D/(tag+'-power.csv')).open('w') as f:
        w=csv.writer(f);w.writerow(['method','budget','n','pass_rate','overrun_rate']);w.writerows(budget)
@lru_cache(None)
def nominal(n,s):return critical(n,s,20)
if __name__=='__main__':
    for tag in sys.argv[1:]:analyze(tag)
