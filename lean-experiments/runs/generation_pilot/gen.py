import json,hashlib,subprocess,time,sys
from pathlib import Path
from tokenizers import Tokenizer
D=Path(__file__).resolve().parent
R=D.parent;ROOT=R.parent
def read(p): return json.loads(p.read_text())
def write(p,x):
    if p.exists():assert read(p)==x,p
    else:p.write_text(json.dumps(x,ensure_ascii=False,indent=1))
def sha(x):return hashlib.sha256(x.encode()).hexdigest()
def inputs(stage,m):
    folder=R/stage
    for r in read(folder/'protocol.json')['rows']:
        pid=r['problem_id']
        if stage=='phase4':
            n=len(read(folder/m/'raw'/pid/'a.json')['tokens'])
            v=read(folder/m/'verified'/pid/f'a_{n}.json')
        else:
            n=len(read(folder/'raw'/(pid+'.json'))['draws'][0]['tokens'])
            v=read(folder/'verified'/pid/f'0_{n}.json')
        if v['status']=='failed':
            errors=[e for e in v['verification']['messages'] if e['severity']=='error']
            yield dict(pid=pid,split=r['split'],statement=r['statement'],n=n,body=v['body'],errors=errors,
                        offset=v['offset'],stopped=v['stopped'])
def pilot():
    data=list(inputs('phase4','deepseek'))
    rows=[]
    for split in ['valid','workbook']:
        candidates=[x for x in data if x['split']==split and x['n']<=384]
        rows+=sorted(candidates,key=lambda x:sha('sp1/'+x['pid']))[:5]
    assert len(rows)==10
    return rows
def prompts(r):
    inst='Complete the Lean 4 proof. Give only concise tactics, no plan or comments. Use at most 160 tokens. '
    base='\n```lean4\nimport Mathlib\n'+r['statement']
    old='\nFirst attempt:\n'+r['body']+'\nLean error:\n'+r['errors'][0]['data'][:300]+'\n'
    for arm,txt in [('restart',''),('repair',old+'Correct the error. Write the entire proof again.'),
         ('change',old+'Use a different mathematical approach. Avoid repeating the failed strategy.'),
         ('lemma','First establish one useful intermediate fact with have, then use it to finish the proof.')]:
        prompt='<|im_start|>user\n'+inst+txt+base+'\n  sorry\n```<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n```lean4\nimport Mathlib\n'+r['statement']+'\n  '
        yield arm,prompt
def run():
    tok=Tokenizer.from_file(str(Path(read(R/'cpu/manifest.json')['model'])/'tokenizer.json'))
    jobs=[]
    for r in pilot():
        for arm,prompt in prompts(r):
            ids=tok.encode(prompt,add_special_tokens=False).ids
            assert tok.decode(ids,skip_special_tokens=False)==prompt and len(ids)<3000
            jobs.append(dict(pid=r['pid'],arm=arm,prompt=prompt,seed=int(sha('gp1/'+r['pid']+'/'+arm)[:8],16),cap=160,ids=ids))
    assert len({r['seed'] for r in jobs})==40
    write(D/'plan.json',jobs)
    (D/'raw').mkdir(exist_ok=True)
    start=time.monotonic()
    with open(D/'decode.log','a') as err:
        p=subprocess.Popen([str(ROOT/'runtime/decode'),str(ROOT/'runtime/goedel-q8.gguf'),'40','12'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=err,text=True)
        print(len(jobs),file=p.stdin)
        for j in jobs: print(j['seed'],j['cap'],len(j['ids']),*j['ids'],file=p.stdin)
        p.stdin.close()
        seen=set()
        for line in p.stdout:
            i,*ids=map(int,line.split()); j=jobs[i]
            assert i not in seen and 0<len(ids)<=160 and not set(ids[:-1])&{151643,151645}
            seen.add(i)
            stopped=ids[-1] in (151643,151645)
            assert stopped or len(ids)==160
            write(D/'raw'/f'{i}.json',dict(tokens=ids,stopped=stopped,raw=tok.decode(ids,skip_special_tokens=False)))
            print(len(seen),j['arm'],j['pid'],len(ids),round(time.monotonic()-start,1),flush=True)
        assert p.wait()==0 and len(seen)==len(jobs)
if __name__=='__main__':run()
