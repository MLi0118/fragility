"""Two pristine, single-threaded Lean checks per distinct endpoint within a draw and batch."""
from protocol import *
import os,fcntl,multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor,wait,FIRST_COMPLETED
def initialize(model):
    global judge
    from check_timeout import LongJudge
    judge=LongJudge(model)
def evaluate(row,tokens):
    with judge as j:
        assert all(w.process is None for p in (j.first,j.second) for w in p.workers)
        y=j.check(row,tokens,duplicate=True)
    assert all(w.process is None for p in (j.first,j.second) for w in p.workers)
    return y
def finish(root,item):
    j,raw,rows,active=item
    labels=[]
    for c,tasks in rows:
        y={a:f.result() for a,f in tasks.items() if f is not None}
        for a,f in tasks.items():
            if f is not None:continue
            if 'A' in y:orig=y['A']
            else:
                i=c['index']
                v=read(root/f'lean-{i//12:04}.json')
                z=read(root/f'raw-{i//12:04}.json')['cases'][i%12]
                assert i==z['index'] and c['row']==z['row'] and c['ends']['A']==z['ends']['A']
                orig=v['labels'][i%12]['A']
            y[a]=dict(status=orig['status'],absorbed=True)
        labels.append(y)
    save(root/f'lean-{j:04}.json',dict(raw=sha(raw),labels=labels,unique=len(active)))
    print('verified',j,'unique',len(active),flush=True)
def run(tag):
    p=verify(tag);root=D/tag;digest=sha(root/'schedule.json')
    j=0;pending=[]
    with ProcessPoolExecutor(max_workers=10,mp_context=mp.get_context('spawn'),initializer=initialize,initargs=(p['model'],)) as pool:
        while True:
            raw=root/f'raw-{j:04}.json'
            if (root/'gpu.error').exists():raise RuntimeError('generator stopped')
            if raw.exists() and len(pending)<14:
                if not (root/f'lean-{j:04}.json').exists():
                    b=read(raw);assert b['plan']==digest
                    tasks={};rows=[]
                    for c in b['cases']:
                        y={}
                        for a in c['route']+('U' if 'fourth' in c else ''):
                            case,r=(c['fourth'],'S') if a=='U' else (c,a)
                            tokens=case['ends'][r]
                            if not case['streams'][r]:
                                assert r in 'ST' and c['ends']['A']==tokens
                                y[a]=None;continue
                            ident=c['index'],tuple(tokens)
                            if ident not in tasks:tasks[ident]=pool.submit(evaluate,c['row'],tokens)
                            y[a]=tasks[ident]
                        rows.append((c,y))
                    pending.append((j,raw,rows,set(tasks.values())))
                j+=1
            elif not pending:
                if (root/'done.json').exists():return
                time.sleep(2)
            else:
                unfinished=[f for item in pending for f in item[-1] if not f.done()]
                if unfinished:wait(unfinished,timeout=1,return_when=FIRST_COMPLETED)
            for item in list(pending):
                if all(f.done() for f in item[-1]):
                    finish(root,item);pending.remove(item)
if __name__=='__main__':
    assert __debug__ and os.environ['LEAN_NUM_THREADS']=='1'
    tag=sys.argv[1];root=D/tag
    with (root/'worker.lock').open('a') as fp:
        fcntl.flock(fp,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:run(tag)
        except BaseException:
            (root/'verifier.error').touch()
            raise
