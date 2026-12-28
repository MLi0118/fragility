from collect import *
from judge import Judge
from guard import guard
def check(m,parity):
    root=D/m/'replication'
    while not (root/'plan.json').exists():time.sleep(2)
    hits,prior=originals(m)
    with Judge(m) as judge:
        for j,b in enumerate(read(root/'plan.json')['blocks']):
            if j%2!=parity:continue
            file=root/f'block-{j}.json'
            while not file.exists():time.sleep(2)
            cs=read(file)['cases']
            target=root/f'verdicts-{j}.json'
            if not target.exists():
                out=[{a:judge.check(hits[c['index']]['row'],c['ends'][a]) for a in 'ST'} for c in cs]
                save_atomic(target,dict(sha=sha(file),out=out))
            v=read(target)
            assert v['sha']==sha(file)
            guard(judge.cpu,prior+[dict(c,row=hits[c['index']]['row'],outcomes=o) for c,o in zip(cs,v['out'],strict=True)])
            print(j,sum(o[a]['status']=='unknown' for o in v['out'] for a in 'ST'),'unknowns',flush=True)
if __name__=='__main__':check('deepseek',int(sys.argv[1]))
