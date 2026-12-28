"""Read only the formal statement for each miniF2F test problem and check compatibility."""
from pathlib import Path
import sys,re,json,hashlib
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[2]))
from workbook import TEST,fields,OPEN,template
from phase4 import CPU
from verifier import Pool
def digest(x):return hashlib.sha256(x.encode()).hexdigest()
def run():
    source=hashlib.sha256(TEST.read_bytes()).hexdigest()
    wb=json.loads((D.parent/'population.json').read_text())
    old={r['template_sha'] for r in wb}
    cpu=CPU('deepseek');seen=set();book=[];report={}
    with Pool() as pool:
        for line in TEST.read_text().splitlines():
            obj=json.loads(line)
            assert obj['split']=='test'
            name,target=fields(obj['formal_statement'])
            assert name not in seen and re.fullmatch(r'\w+',name) and not re.search(r'\b(sorry|admit|axiom|run_tac|set_option|import|initialize|run_cmd|native_decide)\b|#|\x60',target)
            seen.add(name)
            target=target.replace('π','Real.pi')
            statement=f"{OPEN}\n\ntheorem {name} {target} := by"
            h=digest(str(template(target)))
            assert h not in old
            ids=cpu.ids(cpu.prompt(statement))
            r=pool.check('set_option maxHeartbeats 50000\nset_option maxRecDepth 1000\n'+statement,'  skip',timeout=120)
            errors=[m['data'] for m in r['messages'] if m['severity']=='error']
            ok=len(errors)==1 and errors[0].startswith('unsolved goals')
            report[name]=dict(prompt=len(ids),ok=ok,errors=[] if ok else errors)
            if ok and len(ids)<=512:book.append(dict(problem_id=name,split='test',statement=statement,template_sha=h))
    assert len(seen)==244
    book.sort(key=lambda r:r['problem_id'])
    print('eligible',len(book),'unique templates',len(set(r['template_sha'] for r in book)), 'max',max(v['prompt'] for v in report.values()))
    for k,v in report.items():
        if not v['ok'] or v['prompt']>512:print(k,str(v)[:200])
    for name,payload in [('external.json',book),('eligibility.json',dict(source=source,checks=report))]:
        f=D/name
        if f.exists():assert json.loads(f.read_text())==payload
        else:f.write_text(json.dumps(payload,ensure_ascii=False))
if __name__=='__main__':run()
