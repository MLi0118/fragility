from gen import *
from verifier import Pool
from parsing import inspect,parse
import re,concurrent.futures as futures,os
def groups():
    for model in ['deepseek','goedel','3c']:
        for r in inputs('phase3c' if model=='3c' else 'phase4',model):
            yield model,r
def close():
    return 'solve | assumption | rfl | positivity | ring | omega | norm_num | linarith | nlinarith | (norm_num at * <;> nlinarith) | (simp_all <;> try ring) | (field_simp <;> ring)'
def candidates(r):
    body=r['body']; lines=body.splitlines()
    steps=inspect(body); z=close()
    root='  '+z
    yield 'direct',root
    errs=[(a['pos']['line']-r['offset'],a['data']) for a in r['errors']]
    loc,msg=errs[0]
    if loc<=0 or loc>len(lines):loc=len(lines)
    def bad(s):return s['start']<=loc<=s['end']
    j=next((j for j,s in enumerate(steps) if bad(s)),len(steps)-1)
    pre=''.join(s['text'] for s in steps[:j])
    indent=next(len(l)-len(l.lstrip()) for l in lines if l.strip() and not l.strip().startswith('--'))
    sp=' '*indent
    yield 'cut',pre+sp+'all_goals ('+z+')'
    # Force all error-carrying claim blocks to use a freshly synthesized tactic
    # proof, keeping their statements and the subsequent argument.
    patched=[]; used=False
    for i,s in enumerate(steps):
        t=s['text']
        if any(s['start']<=l<=s['end'] for l,_ in errs) or i==j:
            h=re.search(r'(?m)^ +(?:have|suffices)\b[^\n]*?:=',t)
            if h:
                t=t[:h.end()]+' by\n'+sp+'  '+z+'\n'
                used=True
            elif msg.startswith('no goals') or (i==0 and loc==1):t=''
            elif i==len(steps)-1:t=sp+'all_goals ('+z+')\n'
            else:t=''
        patched.append(t)
    yield 'splice',''.join(patched).rstrip()+'\n'+sp+'all_goals ('+z+')'
    # Repair inner obligations while preserving downstream tactics.
    edits=list(lines)
    for l,m in reversed(sorted(errs)):
        if not 1<=l<=len(edits):continue
        old=lines[l-1]; pad=old[:len(old)-len(old.lstrip())]; core=old.strip()
        if not core or core.startswith('--'):continue
        if 'no goals to be solved' in m or 'made no progress' in m:edits[l-1]='';continue
        if m.startswith('unsolved goals'):
            if l==len(lines):edits[l-1]=old+'\n'+pad+z
            continue
        if ':= by ' in core: edits[l-1]=old.split(':= by ')[0]+':= by '+z
        elif core.startswith('have ') and ':=' in core:edits[l-1]=old.split(':=')[0]+':= by '+z
        elif core.startswith(('rw ','simp ','simp_all ')):edits[l-1]=pad+'try '+core
        elif core.startswith(('have ','case ','calc','show ','by_cases ')):continue
        else:
            extra='· ' if core.startswith('·') else '<;> ' if core.startswith('<;>') else ''
            edits[l-1]=pad+extra+'('+z+')'
    yield 'local','\n'.join(edits).rstrip()+'\n'+sp+'all_goals ('+z+')'
def verify(pool,statement,body):
    t=time.monotonic()
    try:inspect(body)
    except ValueError as ex:return dict(ok=False,rejected=str(ex),seconds=0)
    for sec in [35,100]:
        try:
            v=pool.check(statement,body,sec)
            return dict(v,seconds=time.monotonic()-t)
        except RuntimeError:
            if sec==100:return dict(ok=False,timeout=True,seconds=time.monotonic()-t)
def main():
    todo=[];maps=[];seen=set()
    for model,r in groups():
        for arm,body in candidates(r):
            key=sha(r['statement']+'\n'+body)
            maps.append(dict(model=model,pid=r['pid'],split=r['split'],arm=arm,key=key))
            if key not in seen:todo.append((key,r['statement'],body));seen.add(key)
    write(D/'search_plan.json',maps)
    folder=D/'search';folder.mkdir(exist_ok=True)
    def one(job):
        k,s,b=job
        f=folder/(k+'.json')
        if not f.exists():write(f,dict(statement=s,body=b,**verify(pool,s,b)))
        return read(f)['ok']
    start=time.monotonic()
    with Pool(4) as pool,futures.ThreadPoolExecutor(4) as ex:
        tasks=[ex.submit(one,x) for x in sorted(todo,key=lambda x:x[0])]
        print('jobs',len(tasks),flush=True)
        for i,t in enumerate(futures.as_completed(tasks),1):
            win=t.result()
            if i%20==0 or win:print(i,win,round(time.monotonic()-start,1),flush=True)
if __name__=='__main__':main()
