"""Exploratory analysis. Read-only on the replay records."""
from pathlib import Path
from collections import Counter,defaultdict
from scipy.stats import beta,binom,hypergeom,pearsonr
from scipy.special import comb
import math,sys,json,itertools,csv,hashlib
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'design2'/'multilevel'))
from diagnostic import pmf
from worlds import worlds,gain

def read(p):return json.loads(p.read_text())
def save(f,rows):
    with f.open('w',newline='') as h:
        a=csv.DictWriter(h,fieldnames=rows[0].keys())
        a.writeheader();a.writerows(rows)
def load(m):
    folder=D/m
    v=read(folder/'verified.json')
    for path,dig in v['files'].items():
        assert hashlib.sha256((folder/path).read_bytes()).hexdigest()==dig
    original=D.parent/'confirmation'/m
    old=read(original/'result.json')
    n=old['hits']+old['clean']
    prior=sum([read(p)['cases'] for p in sorted(original.glob('group-*.json'))],[])[:n]
    cases=defaultdict(list)
    for f in sorted(folder.glob('block-*.json')):
        raw=read(f)
        for c,label in zip(raw['cases'],read(folder/f.name.replace('block','verdicts'))['outcomes'],strict=True):
            c['outcomes']=label
            cases[c['index']].append(c)
    for i,z in cases.items():
        z.sort(key=lambda c:c['t'])
        assert [a['t'] for a in z]==list(range(len(z))) and len(z) in (16,32,128)
    assert sorted(cases)==read(folder/'plan.json')['ids']
    return n,prior,dict(sorted(cases.items()))

def flag(x):return -1 if x=='unknown' else int(x!='solved')
def triple(c):return [flag(c['outcomes'][a]['status']) for a in 'BST']
def step(r):
    b,s,t=r
    a=0 if min(s,t)==0 or max(s,t)==0 else (-1 if min(s,t)<0 else s*t)
    return None if min(a,b)<0 else b-a

def walk(raw):
    lead=1
    for i,r in enumerate(raw,1):
        k=step(r)
        if k is None:return None,i
        lead+=k
        if not lead:return i,None
    return None,None

def survival(t,k,h):
    """Given k fresh failures, h ending failures, average over their positions."""
    b=np.arange(t+1)
    single=h-2*b
    # b double failure pairs, h-2b mixed pairs, remainder both successes
    mass=comb(t,b)*comb(t-b,single)*2.**single/comb(2*t,h)
    assert np.isclose(mass.sum(),1)
    # l pairs where fresh fails and both endings fail
    l=b[:,None]
    overlap=hypergeom.pmf(l,t,b,k)
    frac=np.maximum(0,1+k-b)/np.maximum(1,1+k-l)
    return float(np.sum(overlap*frac*mass))
def cp(k,n):
    return [float(beta.ppf(.025,k,n-k+1)) if k else 0.,float(beta.ppf(.975,k+1,n-k)) if k<n else 1.]
def curve(name,t=16):
    w,x,q=worlds[name]
    mass=w*x*q*(1-x*x)
    init=mass.sum()
    state=np.zeros((t+2,len(x)))
    state[1]=mass/init
    p=q*(1-x*x);d=(1-q)*x*x
    out=[]
    for h in range(t):
        z=state*(1-p-d)
        z[1:]+=state[:-1]*p;z[:-1]+=state[1:]*d;z[0]=0
        state=z
        out.append(1-state.sum())
    return out

def fit(m,arr):
    names=['P','Q','R'] if m=='goedel' else ['deepseek-0','deepseek-1']
    rng=np.random.default_rng(81925)
    bounds=[]
    for y in arr:
        k=np.sum(y[:,0]==1); h=np.sum(y[:,1:]==1)
        opts=[a*17+b for a in range(h,h+np.sum(y[:,1:]<0)+1) for b in range(k,k+np.sum(y[:,0]<0)+1)]
        bounds.append(opts)
    L={a:np.log(np.maximum(1e-300,pmf(a,16))) for a in names}
    out=[]
    for name in names:
        p=pmf(name,16); v=L[name]
        assert np.isclose(p.sum(),1)
        sim=v[rng.choice(len(v),p=p,size=(100000,len(arr)))].sum(1)
        lo=sum(min(v[o]) for o in bounds);hi=sum(max(v[o]) for o in bounds)
        dif=L[names[0]]-v
        a=curve(name)
        out.append(dict(name=name,g=gain(name),clear4=a[3],clear8=a[7],clear16=a[15],
           ll_min=lo,ll_max=hi,median_sim_ll=np.median(sim),lower_tail_min=(1+sum(sim<=lo))/100001,
           lower_tail_max=(1+sum(sim<=hi))/100001,log_LR_central_min=sum(min(dif[o]) for o in bounds),
           log_LR_central_max=sum(max(dif[o]) for o in bounds)))
    return out

def permute(arr,slot,seed):
    # Perform randomization conditional on the total failures of each arm type
    # and its available positions for each saved prefix.
    rng=np.random.default_rng(seed)
    names=['fresh_lag','ending_lag','fresh_vs_endings','within_pair','ending_role_difference','fresh_slot','ending_slot']
    sums=np.zeros((7,20000))
    def rand(y):
        good=y>=0
        vals=y[good].astype(float)
        n=len(vals)
        z=np.zeros((20000,len(y)))
        if n:
            out=vals[rng.random((20000,n)).argsort(axis=1)]
            out[0]=vals
            z[:,good]=out-vals.mean()
        return z
    for y,indices in zip(arr,slot):
        f=rand(y[:,0]);e=rand(y[:,1:].ravel())
        u=e[:,::2];v=e[:,1::2]
        sums+=np.array([(f[:,:-1]*f[:,1:]).sum(1),(e[:,:-1]*e[:,1:]).sum(1),
                 (f*(u+v)).sum(1),(u*v).sum(1),(u-v).sum(1),
                 f@indices[:,0],e@indices[:,1:].ravel()])
    rows=[]
    for name,z in zip(names,sums):
        avg=z.mean()
        dev=np.abs(z-avg)
        rows.append(dict(test=name,score=z[0],expected=avg,sd=z.std(),p=np.mean(dev>=dev[0]-1e-9)))
    return rows

def inspect(m,cases,prior):
    counts=Counter()
    dupe=defaultdict(list)
    us=[]
    probs=[]
    for i,records in cases.items():
        for c in records:
            triple_u=[]
            for arm in 'BST':
                o=c['outcomes'][arm]
                counts['endpoints']+=1
                if o['second']:
                    counts['duplicate_verifications']+=1
                    counts['duplicate_status_mismatch']+=int(o['first']['status']!=o['second']['status'])
                if o['status']=='unknown':counts['unknown']+=1
                if o['status']=='solved':counts['verified_solutions']+=1
                counts['judge_millis']+=int(1000*sum(o[a]['seconds'] for a in ('first','second') if o.get(a)))
                dupe[(prior[i]['row']['problem_id'],tuple(c['ends'][arm]))].append(o['status'])
                if c['t']<16:
                    s=c['streams'][arm][0]
                    triple_u.append(np.random.Generator(np.random.PCG64(s['seed'])).random(64))
            if c['t']>=16:continue
            us.append(triple_u)
            s,u=[c['streams'][a][0] for a in 'ST']
            assert s['top20']==u['top20']
            ls=np.array(s['top20'][1]);p=np.exp((ls-ls[0])/.7)
            v=p[:np.searchsorted(np.cumsum(p),.95*p.sum())+1];v/=v.sum()
            probs.append(v@v)
            counts['first_token_matches']+=int(s['tokens'][0]==u['tokens'][0])
            counts['identical_ending_pairs']+=int(c['ends']['S']==c['ends']['T'])
    counts['repeated_endpoints']=sum(len(y)-1 for y in dupe.values())
    counts['repeated_status_mismatch']=sum(len(set(y))>1 for y in dupe.values())
    counts['expected_token_matches']=sum(probs)
    counts['sd_token_matches']=math.sqrt(sum(p*(1-p) for p in probs))
    us=np.array(us).transpose(1,0,2).reshape(3,-1)
    for j,k in itertools.combinations(range(3),2):
        r,p=pearsonr(us[j],us[k])
        counts['uniform_r_'+'BST'[j]+'BST'[k]]=r
        counts['uniform_p_'+'BST'[j]+'BST'[k]]=p
    allfiles=sorted((D/m).glob('block*.json'))
    for f in allfiles+[D/m/'old.json',D/m/'repeat.json']:
        z=read(f)
        for t in z['timings']:
            prefix='new_' if f in allfiles else 'control_'
            counts[prefix+'seconds']+=t['prefill_seconds']+t['decode_seconds']
            for k in ('generated','prefill'):counts[prefix+k]+=t[k]
            assert t['width']==512+t['start'] and t['batch']==12
            counts[prefix+'padded_decode_slots']+=12*t['steps']
    return dict(counts)

def analyze(m):
    n,prior,cases=load(m)
    arr=np.array([[triple(c) for c in lst[:16]] for lst in cases.values()])
    slot=np.array([[[c['streams'][a][0]['slot'] for a in 'BST'] for c in lst[:16]] for lst in cases.values()])
    flags=[]
    for (i,z),y in zip(cases.items(),arr):
        v=[triple(c) for c in z]
        steps=[step(r) for r in v]
        hit,unk=walk(v)
        surv=1 if (y<0).any() else survival(16,int(y[:,0].sum()),int(y[:,1:].sum()))
        flags.append(dict(index=i,problem=prior[i]['row']['problem_id'],depth=len(z),cleared=hit,censored=unk,
                   fresh_successes=int((y[:,0]==0).sum()),ending_successes=int((y[:,1:]==0).sum()),
                   unknowns=int((y<0).sum()),up=steps[:16].count(1),down=steps[:16].count(-1),
                   hold=steps[:16].count(0),survival16=surv,trajectory=''.join({1:'+',0:'.',-1:'-',None:'?'}[k] for k in steps)))
    save(D/f'{m}-flags.csv',flags)
    count=[]
    for t in [1,2,4,8,16,32,64,128]:
        z=[r for r in flags if r['depth']>=t]
        k=sum((r['cleared'] or 999)<=t for r in z)
        h=sum((r['censored'] or 999)<=t for r in z)
        count.append(dict(t=t,n=len(z),clear=k,uncertain=h,fraction=k/len(z),lo=cp(k,len(z))[0],hi=cp(k+h,len(z))[1]))
    save(D/f'{m}-curve.csv',count)
    save(D/f'{m}-fits.csv',fit(m,arr))
    save(D/f'{m}-perm.csv',permute(arr,slot,9703))
    old_unk=17-len(cases)
    r=17-count[4]['clear']
    s=np.array([j['survival16'] for j in flags]+[1.]*old_unk)
    ratio=.985/.97
    info=dict(n=n,flags=len(cases),old_unknown=old_unk,retained=r,proxy=r/(1.5*n),smoothed=s.sum()/(1.5*n),
          raw_e=ratio**(n-r)*.5**r,smooth_e=ratio**(n-17)*np.prod(ratio*(1-s)+.5*s),
          diagnostics=inspect(m,cases,prior))
    (D/f'{m}-summary.json').write_text(json.dumps(info,indent=2))
    print(m,info)
if __name__=='__main__':
    analyze(sys.argv[1])
