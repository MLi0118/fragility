from check import *
import re
from collections import Counter
def target(r):
 t=fields(r['statement'])[1]
 match=re.fullmatch(r'\s*(?:\(([^:()]+):\s*ℝ\)\s*:|:\s*∀\s+([^:()]+):\s*ℝ\s*,)\s*(.*)',t,re.S)
 if not match:return
 names=(match[1] or match[2]).split()
 if not(1<=len(names)<=5 and all(re.fullmatch('[a-zA-Z]',x) for x in names)):return
 e=match[3].strip()
 if not re.fullmatch(r'[\s0-9a-zA-Z+*^≤≥()\-/]+',e) or not set(re.findall('[a-zA-Z]',e))<=set(names):return
 if e.count('≤')+e.count('≥')!=1 or len(e)>400:return
 return names,e
if __name__=='__main__':
 z=read(R/'phase3a/workbook/statements.json')
 print(Counter((r['fold'],'/' in target(r)[1]) for r in z if target(r)))
 for r in [r for r in z if r['fold']==4 and target(r)][:16]:print(target(r))
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
import itertools
W=Path(__file__).resolve().parent
def rows(fold=4):
 old=sum([read(R/p/'protocol.json')['rows'] for p in ['phase3b','phase3c','phase4']],[])+read(R/'aware/plan.json')['rows']
 seen={template(fields(r['statement'])[1]) for r in old}
 return [r for r in read(R/'phase3a/workbook/statements.json') if r['fold']==fold and target(r) and '/' not in target(r)[1] and template(fields(r['statement'])[1]) not in seen]
def body(hints):
 return '  intros\n  nlinarith'+(' ['+', '.join('sq_nonneg ('+x+')' for x in hints)+']' if hints else '')
def verify(jobs,workers=4):
 (W/'checks').mkdir(exist_ok=True)
 with Pool(workers) as pool,ThreadPoolExecutor(workers) as ex:
  def job(pair):
   s,b=pair
   p=W/'checks'/(sha(s+'\n'+b)+'.json')
   if p.exists():
    v=read(p);assert v['statement']==s and v['body']==b
    return v['ok']
   v=check(pool,s,b)
   write(p,dict(statement=s,body=b,**v))
   return v['ok']
  start=time.time();tasks=[ex.submit(job,j) for j in sorted(set(jobs),key=lambda j:sha(str(j)))]
  print('unique',len(tasks),flush=True)
  for i,f in enumerate(as_completed(tasks),1):
   f.result()
   if i%40==0 or i==len(tasks):print(i,round(time.time()-start),flush=True)
def simple(r):
 return [a+' - '+b for a,b in itertools.combinations(target(r)[0],2)]
