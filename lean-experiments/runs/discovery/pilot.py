from pathlib import Path
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor,as_completed
import sys,re,time,hashlib,json,csv
from verifier import Pool
from parsing import inspect,BLOCKED
from workbook import template,fields
from dataset import problems
D=Path(__file__).resolve().parent
R=D.parent
def sha(x):return hashlib.sha256(x.encode()).hexdigest()
def read(f):return json.loads(f.read_text())
def store(f,x):
    if f.exists():
        assert read(f)==x,f
        return
    p=f.with_suffix('.tmp')
    p.write_text(json.dumps(x,ensure_ascii=False))
    p.replace(f)
def export(name,rows):
    rows=list(rows)
    with open(D/(name+'.csv'),'w') as f:
        w=csv.DictWriter(f,list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader();w.writerows(rows)
def split(s):
    v=fields(s)[1];depth=0
    for i,c in enumerate(v):
        if c==':' and depth==0:return v[:i].strip(),v[i+1:].strip()
        depth+=int(c in '([{')-int(c in ')]}')
    raise ValueError(s)
def norm(x):return ' '.join(x.split())
def clean(h,g):return norm(h+' : '+g)
def getdata():
    train=read(R/'phase3c/protocol.json')['rows']
    seen=problems()[:30]+train+sum([read(R/f'{p}/protocol.json')['rows'] for p in ['phase3b','phase4']],[])+read(R/'aware/plan.json')['rows']
    used={x['problem_id'] for x in seen}
    patterns={template(fields(x['statement'])[1]) for x in seen}
    claims={};roots=[];held=[]
    for r in train:
        s=r['statement'];p=r['problem_id'];h,g=split(s)
        roots.append(dict(pid=p,s=s,h=h,g=g,group='train'))
        for a in range(2):
            root=R/'phase3c'
            z=read(root/'raw'/f'{p}.json')['draws'][a]
            v=read(root/'verified'/p/f"{a}_{len(z['tokens'])}.json")
            if v['status'] not in ['solved','failed','resource_failure','censored'] or not v.get('body'):continue
            for j,block in enumerate(inspect(v['body'])):
                body=block['text'].rstrip()
                line=next((l for l in body.splitlines() if l.strip() and not l.strip().startswith('--')),'')
                m=re.fullmatch(r'( +)have +(\w+)\s*:\s*([^=].*?)\s*:=.*',line)
                if not m:continue
                pad,name,c=m.groups()
                if (not c.strip() or c[0]=='=' or ':=' in c or BLOCKED.search(c) or any(t in c for t in ('--','/-','-/',';','`','"','?','\\','\n')) or norm(g)==norm(c)):continue
                if not re.search(r'[=<>≥≤≠∈∣∧∨↔→∀∃]|\b(?:Odd|Even|Prime|Nat.Prime)\b',c):continue
                key=sha(clean(h,c))
                tag='passed' if v['status']=='solved' else 'failed'
                st=s.split('theorem ')[0]+'set_option autoImplicit false in\ntheorem probe'+key[:16]+' '+h+' : ('+c+') := by'
                row=claims.setdefault(key,dict(pid=p,s=st,h=h,g=c,group='claim',sources=[]))
                row['sources'].append(dict(pid=p,a=a,block=j,tag=tag,status=v['status'],body=body+'\n'+pad+'exact '+name))
    seen_train={template(clean(r['h'],r['g'])) for r in list(claims.values())+roots}
    for grp,items,n in [('workbook',[r for r in read(R/'phase3a/workbook/statements.json') if r['fold']==4],192),('valid',problems(),60)]:
        k=0
        for r in sorted(items,key=lambda r:sha('d1/'+r['problem_id'])):
            pid=r['problem_id'];s=r['statement'];h,g=split(s)
            t=template(fields(s)[1])
            if pid in used or t in patterns or template(clean(h,g)) in seen_train:continue
            patterns.add(t);used.add(pid)
            held.append(dict(pid=pid,s=s,h=h,g=g,group=grp))
            k+=1
            if k>=n:break
    rows=roots+list(claims.values())+held
    for x in rows:x['id']=sha(x['s'])
    assert len({r['id'] for r in rows})==len(rows)
    return rows
arms=['norm_num','ring','omega','positivity','simp_all','linarith','nlinarith','field_simp <;> ring']
def run(pool,s,b):
    start=time.monotonic()
    try:inspect(b)
    except ValueError:return dict(ok=False,reject=True)
    for limit in [12,32]:
        try:
            r=pool.check(s,b,timeout=limit)
            return dict(ok=bool(r['ok']),audit=r.get('audit'),time=time.monotonic()-start,reason=next((m['data'][:175] for m in r.get('messages',[]) if m['severity']=='error'),''),limit=limit)
        except RuntimeError:
            if limit==32:return dict(ok=False,timeout=True)
def key(s,b):return sha(s+'\n'+b)
def fetch(s,b):
    r=read(D/'checks'/f'{key(s,b)}.json')
    assert r['s']==s and r['b']==b
    return r
def jobs(rows):
    for x in rows:
        for a in arms:yield x['s'],'  '+a
        for w in x.get('sources',[]):yield x['s'],w['body']
def launch(jobs,n,audit=False):
    folder=D/('audit' if audit else 'checks')
    folder.mkdir(exist_ok=True)
    todo={key(s,b):(s,b) for s,b in jobs if not (folder/(key(s,b)+'.json')).exists()}
    def do(k):
        s,b=todo[k]
        r=run(pool,s,b)
        if audit:assert r['ok'] and r['audit']==fetch(s,b)['audit'],k
        store(folder/(k+'.json'),dict(s=s,b=b,**r))
    print('jobs',len(todo),flush=True);start=time.monotonic()
    with Pool(n) as pool,ThreadPoolExecutor(n) as ex:
        for i,v in enumerate(as_completed(ex.submit(do,k) for k in sorted(todo)),1):
            v.result()
            if i%500==0 or i==len(todo):print(i,round(time.monotonic()-start,1),flush=True)
def audit(n):
    launch(((x['s'],x['b']) for x in map(read,(D/'checks').glob('*.json')) if x['ok']),n,True)
if __name__=='__main__':
    rows=getdata();store(D/'plan.json',rows)
    print(len(rows),Counter(r['group'] for r in rows),len(list(jobs(rows))))
    if 'go' in sys.argv:launch(jobs(rows),6)
    if 'audit' in sys.argv:audit(5)
