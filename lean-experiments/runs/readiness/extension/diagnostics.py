"""Recheck streams and totals, estimate conditional controls, paired diagnostics and budgets."""
from independent import read,sha,key
from scores import *
from verify_extension import witness,v
from compare import dynamic
from theory import score,binom
import itertools,csv,numpy as np
from collections import Counter,defaultdict
from scipy.stats import beta
def history():
    seen=set()
    files=list((D.parent/'confirmation').glob('*/group-*.json'))+list((D.parent/'deep_replay').rglob('block-*.json'))+list(O.glob('*/raw-*.json'))
    for path in files:
        for c in read(path)['cases']:
            for obj in [c]+([c['fourth']] if 'fourth' in c else []):
                for segs in obj['streams'].values():
                    for item in segs:
                        assert item['seed'] not in seen
                        seen.add(item['seed'])
    print('previous segments',len(seen))
    return seen
def testperm(pairs,path):
    # Permute observed resolved endpoints within each draw and arm type, preserving slots.
    # Early-only trigger uses t=0 to select. Exclude that first early outcome uniformly.
    rng=np.random.default_rng(7611025)
    labels=['fresh_lag','mid_lag','early_lag','fresh_slot','mid_slot','early_slot','mid_pair','role','fresh_pair','fresh_early','mid_early']
    sims=np.zeros((len(labels),10000))
    for item in pairs:
        parts=[]
        for idx,arr in enumerate(item):
            vals=np.array(arr);y=vals[:,0];good=y>=0
            if not good.all():continue
            row=np.empty((10000,len(y)))
            row[0]=y
            row[1:]=y[rng.random((9999,len(y))).argsort(axis=1)]
            row-=y.mean()
            sims[idx]+=(row[:,:-1]*row[:,1:]).sum(1)
            sims[idx+3]+=row@vals[:,1]
            parts.append(row)
        if len(parts)!=3:continue
        b,x,e=parts;u,w=x[:,0::2],x[:,1::2]
        sims[6:]+=np.stack([(u*w).sum(1),(u-w).sum(1),(b*(u+w)).sum(1),(b*e).sum(1),(e*(u+w)).sum(1)])
    with path.open('w') as f:
        r=csv.writer(f);r.writerow(['test','obs','center','sd','p'])
        for k,row in zip(labels,sims):
            delta=np.abs(row-row.mean())
            p=(delta>=delta[0]-1e-10).mean()
            print('diagnostic',k,round(p,4));r.writerow([k,row[0],row.mean(),row.std(),p])
def analyze(tag,seen):
    root=D/tag
    plan=read(root/'schedule.json');outcome=read(D/(tag+'-result.json'))
    results=list(csv.DictReader((D/(tag+'-scores.csv')).open()))
    print(tag)
    eos=[151643,151645] if tag=='goedel' else [100001]
    registry={};book={};count=Counter();data=defaultdict(dict);slots=defaultdict(dict)
    stage=defaultdict(Counter)
    for raw in sorted(root.glob('raw-*.json')):
        block=read(raw);ver=read(raw.with_name(raw.name.replace('raw','lean')))
        name=block['stage'];k=stage[name]
        assert ver['raw']==sha(raw) and block['plan']==sha(root/'schedule.json')
        for row in block['timings']:
            k['tokens']+=row['generated'];k['gpu_s']+=row['prefill_seconds']+row['decode_seconds']
            k['decode_slots']+=row['steps']*row['batch'];k['prefill']+=row['prefill'];k['peak']=max(k['peak'],row['peak'])
        for c,y in zip(block['cases'],ver['labels'],strict=True):
            i=c['index'];t=c.get('t',-1);a0=key(plan['master'],plan['model'],i)
            if name=='screen':
                assert c['key']==a0 and c['swap']==bool(key(a0,'swap')%2)
                book[i]=c
            else:
                assert c['prompt']==book[i]['prompt'] and not c['swap']
                assert c['key']==key(plan['master'],'early' if 'E' in y else 'future',i,t)
            for a,d in y.items():
                u,j=(c['fourth'],'S') if a=='U' else (c,a)
                if a=='U':assert u['key']==key(a0,'fourth')
                role='R'+str(int((j=='B')^u['swap'])) if j in 'AB' else j
                tok=[] if a in 'AB' else book[i]['ends']['A'][:64 if a=='E' else 128]
                st='base' if name=='screen' else 'early' if a=='E' else 'ref' if t==999 else 'triple'
                for z in u['streams'][j]:
                    assert z['seed']==key(u['key'],role,len(tok)) and z['seed'] not in seen
                    seen.add(z['seed'])
                    assert z['input_hash']==__import__('hashlib').sha256(str(c['prompt']+tok).encode()).hexdigest()
                    tok+=z['tokens']
                assert tok==u['ends'][j] and not set(tok[:-1]).intersection(eos) and (len(tok)==256 or tok[-1] in eos)
                assert (st,t,a) not in data[i]
                code=d['status'];data[i][st,t,a]=-1 if code=='unknown' else int(code!='solved')
                if d.get('absorbed'):
                    assert data[i][st,t,a]==data[i]['base',-1,'A'] and not u['streams'][j];k['absorbed']+=1;continue
                slots[i][st,t,a]=u['streams'][j][0]['slot']
                k['calls']+=1;k[code]+=1
                k['judge_seconds']+=sum(d[r]['seconds'] for r in ('first','second') if d.get(r))
                if d.get('second'):
                    k['duplicates']+=1
                    k['disagree']+=int(d['first']['status']!=d['second']['status'])
                if code=='unknown':continue
                if code=='solved':
                    assert d['second']['status']==d['first']['status']==code and d['second']['verification']['audit']==d['first']['verification']['audit']
                ident=book[i]['row']['problem_id'],tuple(tok)
                k['repeat']+=int(ident in registry)
                k['conflict_with_first']+=int(registry.setdefault(ident,code)!=code)
    for unit in stage.values():count.update(unit)
    del count['peak']
    print('resources',dict(count),'elapsed',read(root/'done.json')['elapsed'])
    (D/(tag+'-accounting.json')).write_text(json.dumps(dict(stage),indent=2))
    n=len(data);assert n==len(results)
    base=retained=cost=0;total=Counter();pairs=[];additional=[]
    for i in range(n):
        d=data[i];r=results[i]
        four=[d['base',-1,a] for a in 'ASTU']
        j=sum(four) if min(four)>=0 else -1
        assert int(r['J'])==j
        total['original_solve']+=int(four[0]==0)
        total['original_unknown']+=int(four[0]==-1)
        total['terminal']+=int(len(book[i]['streams']['A'])<3)
        ref=d.get(('ref',999,'B'),-1)
        hit,spent=dynamic(dict(ends=four,b=ref,k=j,coin=int(key(book[i]['key'],'fair')%2)))
        base+=int(hit!=0);cost+=spent/2
        if hit==1:
            lead=1
            for t in range(8):
                b,x,y=[d['triple',t,a] for a in 'BST']
                cost+=1.5+.5*int(x!=0)
                if b<0 or (min(x,y)<0 and max(x,y)!=0):break
                lead+=b-int(x==y==1)
                if lead==0:break
            retained+=int(lead>0)
        elif hit<0:retained+=1
        if int(r['mid_unc']):total['closed']+=1
        elif r['K'] and j!=4:
            total['closed']+=float(score(8,int(r['K']),int(r['H'])))
        if int(r['wide_unc']):
            total['wide_lower']-=1;total['mid_lower']-=1;continue
        if not r['L']:continue
        k,h,l=[int(r[z]) for z in 'KHL']
        assert k==1+sum(d['triple',t,'B'] for t in range(8))
        assert h==j+sum(d['triple',t,a] for t in range(8) for a in 'ST')
        assert l==sum(d['early',t,'E'] for t in range(9))
        total['wide_lower']+=float(witness(8,k,h,l))
        total['mid_lower']+=float(witness(8,k,h,l,False))
        # Matched midpoint estimator on exactly the same union experiment.
        mid=max(F(0),F(k*h,180)-F(comb(h,3),comb(20,3)))/v(9,20,k,h,l)
        total['matched_mid']+=float(mid)
        total['matched_wide']+=float(r['wide'])
        total['early_larger']+=float(r['wide'])>float(mid)+1e-12
        pairs.append([[(d[z,t,a],slots[i].get((z,t,a),0)) for t in idx for a in arms] for z,idx,arms in
                      [('triple',range(8),'B'),('triple',range(8),'ST'),('early',range(1,9),'E')]])
    print('counts',dict(total))
    print('adaptive start/retained/cost/upper95',base,retained,cost,50*beta.ppf(.95,retained+1,n-retained))
    print('proxy pp closed, signed mid, signed wide, matched mid, matched wide (unresolved excluded from last two sums)',[round(total[k]*a/n,5) for k,a in zip(['closed','mid_lower','wide_lower','matched_mid','matched_wide'],[50,100,100,100,100])])
    print('complete triggered draws',len(pairs))
    testperm(pairs,D/(tag+'-diagnostics.csv'))
    print('cumulative unique segments',len(seen))
if __name__=='__main__':
    seen=history()
    for tag in sys.argv[1:]:analyze(tag,seen)
