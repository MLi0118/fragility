from pathlib import Path
import hashlib,json,time,subprocess,sys
from tokenizers import Tokenizer
from dataset import problems
from workbook import template,fields
D=Path(__file__).resolve().parent
R=D.parent;ROOT=R.parent
def read(p):return json.loads(p.read_text())
def write(p,v):
    if p.exists():
        assert read(p)==v,p
        return
    tmp=p.with_suffix('.part')
    tmp.write_text(json.dumps(v,ensure_ascii=False,indent=1))
    tmp.replace(p)
def sha(x):return hashlib.sha256(x.encode()).hexdigest()
def token():return Tokenizer.from_file(str(Path(read(R/'cpu/manifest.json')['model'])/'tokenizer.json'))
def filehash(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
arms={
'concise':'Keep the plan under ten words. Use concise tactics and no further comments.',
'aware':'Keep the plan under ten words. Use concise tactics and no further comments. First reduce the goal to routine arithmetic or simplification that Lean automation can finish. Complete the proof.',
'standard':'Start with a short plan as a Lean comment and use intermediate have claims.',
'lemma':'Keep the plan under ten words. Prove one useful intermediate fact with have, then use it to finish concisely.',
'solver':'Keep the plan under ten words. Choose an appropriate finishing tactic (omega, ring, norm_num, linarith, nlinarith or simp_all). Write the shortest setup for that tactic, then apply it.'}
def build():
    tok=token()
    valid=problems()
    past=valid[:30]+sum([read(R/k/'protocol.json')['rows'] for k in ['phase3b','phase3c','phase4']],[])
    ids={x['problem_id'] for x in past}
    seen={template(fields(x['statement'])[1]) for x in past}
    rows=[];jobs=[]
    for split,choices in [('valid',valid),('workbook',[r for r in read(R/'phase3a/workbook/statements.json') if r['fold']==3])]:
        n=0
        for r in sorted(choices,key=lambda x:sha('awa1/'+x['problem_id'])):
            pid=r['problem_id'];s=r['statement'];k=template(fields(s)[1])
            if pid in ids or k in seen:continue
            batch=[]
            for a,msg in arms.items():
                body='\n```lean4\nimport Mathlib\n'+s
                prompt='<|im_start|>user\nComplete the following Lean 4 proof. '+msg+' Return only the completed Lean code.'+body+'\n  sorry\n```<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n```lean4\nimport Mathlib\n'+s+'\n  -- Plan:'
                seq=tok.encode(prompt,add_special_tokens=False).ids
                assert tok.decode(seq,skip_special_tokens=False)==prompt
                batch.append(dict(pid=pid,arm=a,ids=seq,cap=256,seed=int(sha('awaregen/'+pid)[:8],16),prompt=prompt,split=split))
            if max(len(x['ids']) for x in batch)>768:continue
            ids.add(pid);seen.add(k)
            rows.append(r);jobs+=batch if n<8 else batch[:2];n+=1
            if n==32:break
        assert n==32
    # Keep both members of each pair in one of two balanced batches.
    jobs.sort(key=lambda j:(sha('pair/'+j['pid']),sha('order/'+j['arm']+j['pid'])))
    assert len(jobs)==176 and len({x['seed'] for x in jobs})==64
    return rows,jobs
def main():
    rows,jobs=build()
    w=ROOT/'runtime/goedel-q8.gguf'
    write(D/'plan.json',dict(rows=rows,jobs=jobs,hash={f.name:filehash(f) for f in [D/'design.md',D/'decode',D/'run.py',ROOT/'parsing.py',ROOT/'verifier.py']},weights=read(R/'phase4/goedel/initial.json')['sha']))
    tok=token()
    (D/'raw').mkdir(exist_ok=True)
    mid=88
    while jobs[mid-1]['pid']==jobs[mid]['pid']:mid+=1
    print(len(jobs),mid,sum(len(x['ids']) for x in jobs),max(len(x['ids']) for x in jobs),flush=True)
    assert mid<=92
    for start,end in [(0,mid),(mid,len(jobs))]:
        if all((D/'raw'/f'{i}.json').exists() for i in range(start,end)):continue
        t=time.monotonic()
        with open(D/'decoder.log','a') as err:
            p=subprocess.Popen([str(D/'decode'),str(w),str(end-start),'16'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=err,text=True)
            print(end-start,file=p.stdin)
            for j in jobs[start:end]:
                print(j['seed'],j['cap'],len(j['ids']),*j['ids'],file=p.stdin)
            p.stdin.close()
            seen=set()
            for line in p.stdout:
                idx,*seq=map(int,line.split());i=start+idx
                assert start<=i<end and i not in seen and 0<len(seq)<=256
                seen.add(i)
                eos=seq[-1] in (151645,151643)
                assert (eos or len(seq)==256) and not set(seq[:-1])&{151645,151643}
                write(D/'raw'/f'{i}.json',dict(index=i,ids=seq,raw=tok.decode(seq,skip_special_tokens=False),stopped=eos))
                print(len(seen)+start,i,len(seq),round(time.monotonic()-t,1),flush=True)
            assert p.wait()==0 and len(seen)==end-start
            write(D/f'batch{start}.json',dict(seconds=time.monotonic()-t,start=start,end=end))
if __name__=='__main__':main()
