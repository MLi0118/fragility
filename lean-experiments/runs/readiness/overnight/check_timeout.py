"""Separate sensitivity check. Keep Lean options identical and change only the watchdog."""
import sys,time,json
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
import judge
from setup_dev import read
from judge import Pool
class Extended(Pool):
    def check(self,statement,body,timeout=30):return super().check(statement,body,timeout=120)
class LongJudge(judge.Judge):
    def __init__(self,model):
        self.cpu=judge.CPU(model)
        self.first=Extended()
        self.second=Extended()
if __name__=='__main__':
    file=D/'timeout-check.jsonl'
    done=set()
    if file.exists():
        done={tuple(json.loads(l)['key']) for l in file.read_text().splitlines()}
    with LongJudge('deepseek') as j,file.open('a') as out:
        for f in sorted((D/'dev').glob('lean-*.json')):
            raw=read(f.with_name(f.name.replace('lean','raw')))['cases']
            for c,v in zip(raw,read(f)['labels'],strict=True):
                for a,z in v.items():
                    key=(f.name,c['index'],c.get('t',-1),a)
                    if z['status']!='unknown' or key in done:continue
                    toks=c['fourth']['ends']['S'] if a=='U' else c['ends'][a]
                    res=j.check(c['row'],toks)
                    print(json.dumps(dict(key=key,result=res)),file=out,flush=True)
                    print(key,res['status'],res['first']['seconds'],flush=True)
