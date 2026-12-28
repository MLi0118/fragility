"""Resource-capped Lean endpoint. Fail closed on uncertain execution."""
from pathlib import Path
import sys,json,time
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
from phase4 import CPU
from phase4_check import materialize
from parsing import evaluate
from verifier import Pool

OPTIONS="set_option maxHeartbeats 50000\nset_option maxRecDepth 1000\n"
class Judge:
    def __init__(self,model):
        self.cpu=CPU(model)
        self.first=Pool()
        self.second=Pool()
    def __enter__(self):return self
    def __exit__(self,*args):
        self.first.__exit__(*args)
        self.second.__exit__(*args)
    def once(self,row,tokens,second=False):
        pool=self.second if second else self.first
        start=time.monotonic()
        class Timed:
            def check(self,statement,body):
                return pool.check(OPTIONS+statement,body,timeout=30)
        try:
            v=evaluate(Timed(),row['statement'],materialize(self.cpu,tokens))
            if v['status']=='resource_failure':
                # Physical resource or infrastructure failures are not logical verdicts.
                messages=v['verification']['messages']
                if any('out of memory' in m['data'].lower() or 'stack overflow' in m['data'].lower() for m in messages):
                    v['status']='unknown'
        except (RuntimeError, BrokenPipeError, json.JSONDecodeError) as e:
            v=dict(status='unknown',detail=str(e)[:500])
        return dict(v,seconds=time.monotonic()-start)
    def check(self,row,tokens,duplicate=False):
        v=self.once(row,tokens)
        w=self.once(row,tokens,True) if duplicate or v['status']=='solved' else None
        status=v['status']
        if w and (w['status']!=status or (status=='solved' and
            (v['body']!=w['body'] or v['verification']['audit']!=w['verification']['audit']))):
            status='unknown'
        return dict(status=status,first=v,second=w)

if __name__=='__main__':
    d=HERE.parent/'validation_pilot'
    rows={r['problem_id']:r for r in json.loads((d/'protocol.json').read_text())['cohort']}
    for model in ('goedel','deepseek'):
        tests=[json.loads(f.read_text()) for f in sorted((d/model/'verified').glob('*.json'))]
        tests=[x for x in tests if x['status']=='worker_limit']+[x for x in tests if x['status']=='solved']
        with Judge(model) as judge, (HERE/(model+'-regression.jsonl')).open('w') as f:
            for i,x in enumerate(tests):
                z=judge.check(rows[x['pid']],x['tokens'],True)
                print(json.dumps(dict(pid=x['pid'],prior=x['status'],tokens=x['tokens'],**z)),file=f,flush=True)
                if i%20==0 or z['status']!='solved':
                    print(model,i,x['pid'],x['status'],z['status'],round(z['first']['seconds'],3),flush=True)
