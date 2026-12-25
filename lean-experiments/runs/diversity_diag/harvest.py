"""Read the frozen archive, recover full responses and keep conditional designs separate."""
import hashlib, json, re, csv, os
from collections import defaultdict,Counter
from pathlib import Path
from tokenizers import Tokenizer
from statistics import mean

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
R=ROOT/'runs'
def j(p):return json.loads(p.read_text())
def sha(x):return hashlib.sha256(x).hexdigest()
def csvout(name,rows):
    rows=list(rows)
    with (OUT/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader();w.writerows(rows)

def scan():
    files=[]
    for base in [ROOT,ROOT.parent/'proof_fragility']:
        if not base.exists():continue
        def err(e):raise e
        for folder,dirs,fn in os.walk(base,onerror=err):
            p=Path(folder)
            dirs[:]=[s for s in dirs if p/s!=OUT]
            for name in fn:
                if not name.lower().endswith(('.json','.jsonl')):continue
                f=p/name;rel=f.relative_to(base)
                buf=f.read_bytes()
                path=str(rel)
                kind='metadata, reports or derived data'
                if path.startswith('runtime/'): kind='runtime asset'
                if re.search(r'/raw/|^runs/phase2b/(initial|primary|fresh)/|cpu/(batch-|suffix-smoke)',path):kind='draw source'
                if re.search('/(checks|verified|rechecked|capped)/',path):kind='verification or recheck'
                files.append(dict(root=base.name,file=path,size=len(buf),sha256=sha(buf),kind=kind,
                     raw_field=b'"raw"' in buf,token_field=any(x in buf for x in [b'"tokens"',b'"token_ids"'])))
    csvout('files',sorted(files,key=lambda r:r['file']))
    print('scan',len(files),Counter(r['kind'] for r in files))
    # Earlier runs that supply stored file-level digests.
    checked=0
    for stage in ['phase3a','phase3b','phase3c','phase4']:
        p=R/stage
        hashes=j(p/'artifacts.json')
        for k,h in hashes.get('hashes',hashes).items():
            f=(ROOT if stage in ('phase3c','phase4') else p)/k
            if f.is_relative_to(p) and f.suffix=='.json':
                assert sha(f.read_bytes())==h,f
                checked+=1
    print('archive hashes matched',checked)

G='Goedel-Prover-V2-8B'
D='DeepSeek-Prover-V2-7B'
PLAN='  -- Plan:'
pools=defaultdict(lambda:defaultdict(list))
config={}
def add(c,pid,src,raw,v,n,cap,kind,split='valid',model=G,prec='Q8',loss=None,supp=False):
    status=v['status']
    meta=(kind,split,model,prec,supp)
    assert config.setdefault(c,meta)==meta
    pools[c][pid].append(dict(source=str(src),raw=raw,n=n,cap=cap,ok=int(status=='solved'),status=status,
                              value=-mean(loss) if loss is not None else None))
def join(tok,prefix,draw):
    ids=draw['token_ids']
    assert tok.decode(ids,skip_special_tokens=False)==draw['raw']
    if isinstance(prefix,list):
        return PLAN+tok.decode(prefix+ids,skip_special_tokens=False)
    return (prefix or PLAN)+draw['raw']
def endpoint(v,statement,ids,tok):
    raw=tok.decode(ids,skip_special_tokens=False)
    raw=raw.removesuffix("<｜end▁of▁sentence｜>")+"<|im_end|>" if raw.endswith("<｜end▁of▁sentence｜>") else raw
    if raw.endswith("<|endoftext|>"):raw=raw.removesuffix("<|endoftext|>")+"<|im_end|>"
    assert v['raw_sha']==sha(raw.encode()) and v['source']==sha(str((statement,ids)).encode())
def load():
    pools.clear()
    config.clear()
    statements={r['problem_id']:r['statement'] for r in j(R/'phase4/protocol.json')['rows']}
    gt=Tokenizer.from_file(str(Path(j(R/'cpu/manifest.json')['model'])/'tokenizer.json'))
    dt=Tokenizer.from_file(str(ROOT/'runtime/deepseek-prover/tokenizer.json'))
    cpu=j(R/'cpu/checked/attempts.json')
    for d in cpu:
        add('cpu',d['problem_id'],'cpu/batch-000#'+str(d['attempt']),PLAN+d['raw'],d,d['generated_tokens'],512,'smoke',prec='BF16')
    smoke=j(R/'cpu/suffix-smoke.json')
    for (stmt,pre),d,v in zip(smoke["inputs"],smoke["draws"],smoke["checks"],strict=True):
        pid=re.search(r'theorem (\w+)',stmt)[1]
        add('cpu.suffix',pid,'cpu/suffix-smoke',pre+d['raw'],v,d['generated_tokens'],64,'solved-prefix smoke',prec='BF16')
    p=R/'phase2b'
    orig={d['key']:d for d in j(p/'attempts.json')}
    for phase in ['initial','primary','fresh']:
        for f in sorted((p/phase).rglob('*.json')):
            d=j(f);v=j(p/'checks'/f.relative_to(p))
            assert v['source']==sha(f.read_bytes())
            pid,*parts=f.relative_to(p/phase).parts
            pre=''
            if phase!='initial':
                a,cut,_=parts
                pre=''.join(s['text'] for s in orig[pid+'/'+a]['steps'][:int(cut)])
            kind='initial' if phase=='initial' else 'repair' if pre else 'restart'
            name='2B' if phase=='initial' else '2B.'+phase+'.'+kind
            add(name,pid,d['key'],join(gt,pre,d),v,d['generated_tokens'],d['limit'],kind)
    for stage in ('phase3a','phase3b'):
        p=R/stage
        action=j(p/'actions.json')
        if stage=='phase3a':
            pref={a["key"]:a["prefix"] for a in action}
        else:
            pref={a["problem_id"]+'/'+k:v for a in action for k,v in a['choices'].items()}
        for f in sorted((p/'raw').rglob('*.json')):
            d=j(f);v=j(p/'verified'/f.relative_to(p/'raw'))
            assert sha(f.read_bytes())==v['source']
            st,pid,*path,i=d['key'].split('/')
            key='/'.join([pid]+path)
            act=re.sub(r'\d+$','',path[-1])
            pre='' if act in ('initial','delay') else pref[key]
            name=st.upper()+'.'+('restart' if act=='delay' else act)
            args=(pid,d['key'],join(gt,pre,d),v,d['generated_tokens'],d['limit'])
            split='workbook' if st=='3b' else 'valid'
            add(name,*args,'initial' if act=='initial' else 'restart' if not pre else 'repair',split)
            if st=='3b' and act=='restart':add('3B.four',*args,'restart only, no delay',split,supp=True)
    p=R/'phase3c'
    for f in sorted((p/'raw').glob('*.json')):
        pid=f.stem
        for i,d in enumerate(j(f)['draws']):
            n=len(d['tokens']);v=j(p/'verified'/pid/f'{i}_{n}.json')
            assert n==len(d['nll']) and v["source"]==sha(f.read_bytes())
            assert d["raw"]==gt.decode(d['tokens'],skip_special_tokens=False)
            add('3C',pid,'3c/'+pid+'/'+str(i),PLAN+d['raw'],v,n,1536,'initial','workbook',prec='BF16',loss=d['nll'])
    for model in ['goedel','deepseek','concise']:
        p=R/'phase4'/model
        tok=dt if model=='deepseek' else gt
        for dr in sorted((p/'raw').iterdir()):
            pid=dr.name;split='workbook' if pid.startswith('lean_workbook') else 'valid'
            spec=D if model=='deepseek' else G
            a=j(dr/'a.json')['tokens']
            for f in sorted(dr.glob('*.json')):
                d=j(f);arm=f.stem;ids=d['tokens'];n=len(ids)
                assert tok.decode(ids,skip_special_tokens=False)==d['raw']
                v=j(p/'verified'/pid/f'{arm}_{n}.json')
                assert v['end']==n and v['arm']==arm and v['pid']==pid
                action=arm.rstrip('12') if arm not in ('a','b') else 'main'
                full=(a[:768] if action=='keep' else [])+ids
                endpoint(v,statements[pid],full,tok)
                raw=PLAN+tok.decode(full,skip_special_tokens=False)
                tag='4.'+model;src=tag+'/'+pid+'/'+arm
                add(tag+('.'+action if action!='main' else ''),pid,src,raw,v,n,d['cap'],
                    {'new':'restart','keep':'repair','main':'initial'}[action],'both',spec)
                if arm in ('a','b') and (dr/'new1.json').exists():
                    k=min(768,n)
                    v2=j(p/'verified'/pid/f'{arm}_{k}.json')
                    endpoint(v2,statements[pid],ids[:k],tok)
                    add(tag+'.retry4gate',pid,src+'@768',PLAN+tok.decode(ids[:k],skip_special_tokens=False),v2,k,768,
                        'outcome-selected A plus b and two fresh restarts','both',spec,supp=True)
                    if arm=='b':add(tag+'.retry3',pid,src+'@768',PLAN+tok.decode(ids[:k],skip_special_tokens=False),v2,k,768,
                        'b at 768 plus two fresh restarts','both',spec,supp=True)
    for model in ['goedel','deepseek','concise']:
        tag='4.'+model
        for pid,ds in pools[tag].items():
            split='workbook' if pid.startswith('lean_workbook') else 'valid'
            for suffix in [split]:
                pools[tag+'.'+suffix][pid]=ds
                config[tag+'.'+suffix]=('initial subgroup',split,config[tag][2],'Q8',True)
            if model=='concise':continue
            if pid in pools[tag+'.new']:
                for var in ['.retry3','.retry4gate']:pools[tag+var][pid].extend(pools[tag+'.new'][pid])
    # Portfolio diagnostics use the same tasks but heterogeneous prompts/models.
    for name,sources in [('4.prompt4',['goedel','concise']),('4.portfolio4',['goedel','deepseek']),('4.portfolio6',['goedel','deepseek','concise'])]:
        for pid in pools['4.goedel']:
            pools[name][pid]=sum((pools['4.'+s][pid] for s in sources),[])
        config[name]=('heterogeneous pool','both',G if name=='4.prompt4' else G+' + '+D,'Q8',True)
    # Known failed first attempt is not an exchangeable member of the primary retry pool.
    for pid,ds in pools['3B.restart'].items():
        pools['3B.with_gate'][pid]=pools['3B.initial'][pid]+ds
    config['3B.with_gate']=('outcome-selected sensitivity','workbook',G,'Q8',True)
    for name,groups in pools.items():
        for pid,ds in groups.items():
            assert len(set(d['source'] for d in ds))==len(ds)
    return pools

def inventory():
    for c,groups in pools.items():
        kind,split,model,precision,supp=config[c]
        flat=sum(groups.values(),[])
        yield dict(corpus=c,design=kind,dataset=split,model=model,precision=precision,
                   overlapping_view=supp,problems=len(groups),draws=len(flat),
                   M_frequency=dict(sorted(Counter(map(len,groups.values())).items())),
                   limits=sorted(set(d['cap'] for d in flat)),temperature=.7,top_k=20,top_p=.95,
                   pass1=mean(mean(x['ok'] for x in ds) for ds in groups.values()),
                   pass1_micro=mean(x['ok'] for x in flat),passM=mean(any(x['ok'] for x in ds) for ds in groups.values()),
                   mixed=sum(0<sum(x['ok'] for x in ds)<len(ds) for ds in groups.values()),
                   logged_value='negative mean NLL' if c=='3C' else 'N/A',
                   statuses=dict(Counter(d['status'] for d in flat)))

if __name__=='__main__':
    scan();load();csvout('inventory',inventory())
    for r in inventory():print(r['corpus'],r['problems'],r['draws'],r['mixed'],round(r['pass1'],3),round(r['passM'],3))
    print('nonoverlapping',sum(r['draws'] for r in inventory() if not r['overlapping_view']))
