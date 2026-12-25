from pool import *
from score import test,export,holm
def jobs_for(r,data):
 arms={'plain':[], 'pair':simple(r)}
 arms.update({k:(a['hints'] or []) for k,a in data.items()})
 for arm,h in arms.items():
  b=body(h)
  if '∀' in r['statement']:b=b.replace('  intros\n','  intro '+' '.join(target(r)[0])+'\n')
  yield arm,b
def todo(fold=4):
 plan=read(W/f'extended{fold}.json')
 for r in rows(fold):
  for arm,b in jobs_for(r,plan[r['problem_id']]):yield r,arm,b
def audit():
 dest=W/'audits';dest.mkdir(exist_ok=True)
 with Pool(7) as pool,ThreadPoolExecutor(7) as ex:
  def job(p):
   v=read(p)
   assert sha(v['statement']+'\n'+v['body'])==p.stem
   if v['ok']:
    f=dest/p.name
    if not f.exists():write(f,check(pool,v['statement'],v['body']))
    a=read(f);assert a['ok'] and a['audit']==v['audit']
  list(ex.map(job,(W/'checks').glob('*.json')))
def run(fold):
 from collections import defaultdict
 z=defaultdict(dict);trace=[]
 for r,arm,b in todo(fold):
  key=sha(r['statement']+'\n'+b)
  v=read(W/'checks'/(key+'.json'));pid=r['problem_id']
  assert v['body']==b and v['statement']==r['statement']
  assert not any('unknown identifier' in m['data'] for m in v.get('messages',[])),v['statement']
  z[arm][pid]=int(v['ok'])
  trace.append(dict(pid=pid,arm=arm,key=key,ok=v['ok'],seconds=v['seconds'],timeout=v.get('timeout',False),hints=b.count('sq_nonneg')))
 print('fold',fold,'timeout views',sum(r['timeout'] for r in trace))
 for a in list(z)[1:]:z['plain+'+a]={p:max(w,z['plain'][p]) for p,w in z[a].items()}
 out=[]
 for a in z:
  print(a,sum(z[a].values()),end=' | ')
  for b in ['plain','pair','passed','dsos','triples','ds_passed','symbolic','weighted']:
   if a==b:continue
   assert list(z[a])==list(z[b])
   out.append(dict(arm=a,ref=b,**test(list(z[a].values()),list(z[b].values()))))
 print()
 save('hints'+str(fold),trace);save('tests'+str(fold),holm(out))
def save(name,items):
 with open(W/(name+'.csv'),'w') as f:
  w=csv.DictWriter(f,fieldnames=list(items[0]));w.writeheader();w.writerows(items)
if __name__=='__main__':
 fold=int(sys.argv[1])
 verify([(r['statement'],b) for r,arm,b in todo(fold)])
 run(fold)
 if 'audit' in sys.argv:audit()
