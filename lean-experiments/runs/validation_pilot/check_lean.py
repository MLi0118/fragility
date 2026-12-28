"""Consume only this pilot's saved outputs. Deduplicate identical proof endpoints by token IDs."""
from pathlib import Path
import sys,os,time,json,hashlib
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from queue import Queue
os.environ['LEAN_NUM_THREADS']='3'
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parents[1]))
from phase4 import CPU
from phase4_check import check
from verifier import Pool
def read(p):return json.loads(p.read_text())
def save(p,x):
    tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(x,ensure_ascii=False))
    tmp.replace(p)
def name(pid,tokens):return pid+'-'+hashlib.sha256(str(tokens).encode()).hexdigest()[:24]+'.json'
def run(m,mode):
    base=out/m; dest=base/mode
    dest.mkdir(parents=True,exist_ok=True)
    cpu=CPU(m); queue=Queue()
    rows=read(out/'protocol.json')['cohort']
    todo={(r['problem_id'],j):r for r in rows for j in ['A0','A128','B128','S128','T128','A256','B256','S256','T256','A512','A768','B768','S768','T768']}
    submitted=set()
    def one(row,tokens,f):
        pool=queue.get()
        try:
            result=check(pool,cpu,row,tokens)
        except (RuntimeError,BrokenPipeError) as e:
            result=dict(status='infrastructure_error',exception=str(e))
            pool.workers[0].close()
        finally:queue.put(pool)
        save(f,dict(tokens=tokens,pid=row['problem_id'],**result))
        return result['status']
    with ExitStack() as context:
        for i in range(3):queue.put(context.enter_context(Pool()))
        executor=context.enter_context(ThreadPoolExecutor(3))
        futures=[]
        while todo or futures:
            for pid,j in sorted(todo):
                p=base/'raw'/(pid+'-'+j+'.json')
                if not p.exists():continue
                row=todo.pop((pid,j))
                tokens=read(p)['tokens']; file=name(pid,tokens)
                if file in submitted:continue
                submitted.add(file)
                f=dest/file
                if f.exists():
                    assert read(f)['tokens']==tokens
                    continue
                if mode=='audit':
                    status=read(base/'verified'/file)['status']
                    if status not in ('solved','worker_limit','infrastructure_error') and int(hashlib.sha256(file.encode()).hexdigest()[:6],16)%6:continue
                futures.append((file,executor.submit(one,row,tokens,f)))
            for f,result in list(futures):
                if result.done():
                    print(m,mode,f,result.result(),len(todo),len(futures),flush=True)
                    futures.remove((f,result))
            if todo or futures:time.sleep(1)
    print(m,mode,'finished',len(list(dest.glob('*.json'))),flush=True)
if __name__=='__main__':
    for model in ['goedel','deepseek']:
        for mode in ('verified','audit'):run(model,mode)
