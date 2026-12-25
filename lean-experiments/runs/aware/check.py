"""New verified proofs only. Frozen trusted headers and a fixed symbolic solver."""
from run import *
from parsing import parse,inspect
from verifier import Pool
from concurrent.futures import ThreadPoolExecutor,as_completed
from tokenizers import Tokenizer
import csv,os
CLOSE='solve | assumption | rfl | positivity | ring | omega | norm_num | linarith | nlinarith | (norm_num at * <;> nlinarith) | (simp_all <;> try ring) | (field_simp <;> ring)'
ROOTBODY='  intros\n  try simp_all\n  all_goals ('+CLOSE+')'
def proposal(b):
    if not b:return ROOTBODY
    try:s=inspect(b)
    except ValueError:return ROOTBODY
    pre=''.join(x['text'] for x in s[:-1])
    if not pre.strip():return '  '+CLOSE
    pad=next(len(l)-len(l.lstrip()) for l in pre.splitlines() if l.strip() and not l.strip().startswith('--'))
    return pre+' '*pad+'all_goals ('+CLOSE+')'
def check(pool,s,b):
    start=time.monotonic()
    try:inspect(b)
    except ValueError as err:return dict(ok=False,seconds=0,reason=str(err))
    for timeout in (45,180):
        try:
            result=pool.check(s,b,timeout)
            return dict(result,seconds=time.monotonic()-start,limit=timeout)
        except RuntimeError:
            if timeout==180:return dict(ok=False,timeout=True,seconds=time.monotonic()-start)
def cache(s,b):
    k=sha(s+'\n'+b);p=D/'checked'/(k+'.json')
    if p.exists():
        v=read(p);assert v['statement']==s and v['body']==b
        return v
def batch(todo,n):
    # Content-based deduplication does not change per-policy accounting.
    todo={sha(s+'\n'+b):(s,b) for s,b in todo if b and not cache(s,b)}
    def worker(k):
        s,b=todo[k]
        v=check(pool,s,b)
        write(D/'checked'/(k+'.json'),dict(statement=s,body=b,**v))
        return v['ok']
    with Pool(n) as pool,ThreadPoolExecutor(n) as ex:
        print('checking',len(todo),flush=True)
        start=time.monotonic()
        for i,x in enumerate(as_completed([ex.submit(worker,k) for k in sorted(todo)]),1):
            x.result()
            if i%50==0 or i==len(todo):print(i,round(time.monotonic()-start,2),flush=True)
def audit(n,subset=None):
    def refresh(f):
        v=read(f)
        assert f.stem==sha(v['statement']+'\n'+v['body'])
        dest=D/'audit'/f.name
        if v['ok'] and not dest.exists():
            x=check(pool,v['statement'],v['body'])
            assert x['ok'] and x['audit']==v['audit'],f
            write(dest,x)
    with Pool(n) as pool,ThreadPoolExecutor(n) as ex:
        list(ex.map(refresh,sorted((D/'checked').glob('*.json')) if subset is None else subset))
def archived():
    for m in ['goedel','concise','deepseek','3c']:
        is3=m=='3c';parent=R/('phase3c' if is3 else 'phase4')
        root=parent if is3 else parent/m
        for r in read(parent/'protocol.json')['rows']:
            pid=r['problem_id'];s=r['statement']
            for i in range(2):
                d=read(root/'raw'/(pid+'.json'))['draws'][i] if is3 else read(root/'raw'/pid/('ab'[i]+'.json'))
                idx=str(i) if is3 else 'ab'[i]
                full=len(d['tokens'])
                for t in ([512,768,1024,1536] if is3 else [256,512,1024,1536]):
                    end=min(full,t)
                    v=read(root/'verified'/pid/f'{idx}_{end}.json')
                    assert end==v['end'] and v['stopped']==(d['tokens'][end-1] in (100001,) if m=='deepseek' else d['tokens'][end-1] in (151643,151645))
                    b=v.get('body') if v['status'] in ['solved','failed','censored','resource_failure','rejected'] else None
                    yield dict(model=m,pid=pid,split=r['split'],idx=i,cap=t,n=end,s=s,b=b,status=v['status'],raw=int(v['status']=='solved'),stopped=v['stopped'],seconds=v['seconds'])
def fresh(maxid=176):
    plan=read(D/'plan.json');tok=token()
    ss={r['problem_id']:r['statement'] for r in plan['rows']}
    for i,j in enumerate(plan['jobs'][:maxid]):
        d=read(D/'raw'/f'{i}.json');s=ss[j['pid']]
        assert d['index']==i and tok.decode(d['ids'],skip_special_tokens=False)==d['raw']
        for cap in (128,256):
            seq=d['ids'][:cap]
            stopped=seq[-1] in (151643,151645)
            p=parse(dict(raw=tok.decode(seq,skip_special_tokens=False),stopped=stopped))
            yield dict(model=j['arm'],pid=j['pid'],split=j['split'],idx=i,cap=cap,n=len(seq),s=s,
                       b=p.get('body') if p['status']=='parsed' else None,status=p['status'],stopped=stopped,prompt=len(j['ids']))
def process(ds,n):
    todo=[]
    for r in ds:
        s,b=r['s'],r['b']
        if 'raw' not in r and b:todo.append((s,b))
        if r.get('raw')!=1:todo.extend([(s,ROOTBODY),(s,proposal(b))])
    batch(todo,n)
if __name__=='__main__':
    for sub in ('checked','audit'):(D/sub).mkdir(exist_ok=True)
    mode=sys.argv[1];n=int(sys.argv[2])
    if mode=='archive':process(archived(),n)
    elif mode=='audit':audit(n)
    else:process(fresh(int(mode)),n)
