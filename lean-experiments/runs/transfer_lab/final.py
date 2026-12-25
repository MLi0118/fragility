from distill import *
from evaluate import audit
def verifydata():
 for stage in ['phase3c','phase4']:
  base=R/stage
  for k,v in read(base/'artifacts.json').items():
   f=ROOT/k
   if f.suffix=='.json' and f.is_relative_to(base):assert filehash(f)==v,k
 print('archive digests verified')
 for label,lib in zip(['failed','passed'],mine()):
  assert read(W/f'{label}.json')==[[[list(m),int(c)] for m,c in t] for t in lib]
 old=sum([read(R/p/'protocol.json')['rows'] for p in ['phase3b','phase3c','phase4']],[])+read(R/'aware/plan.json')['rows']
 seen={template(fields(r['statement'])[1]) for r in old}
 z=sum([rows(i) for i in range(5)],[])
 assert len(z)==len({template(fields(r['statement'])[1]) for r in z})
 assert not any(template(fields(r['statement'])[1]) in seen for r in z)
 print(len(z),'disjoint templates')
def summarize():
 plan=read(W/'replicate.json')
 d=defaultdict(list);out=[];trials=[];metrics=[];tests=[]
 for r in get():
  pid=r['problem_id']
  for a,j in plan[pid].items():
   s=r['statement'];b=encode(r,j['hints'])
   key=sha(s+'\n'+b)
   v=read(W/'checks'/(key+'.json'))
   assert (s,b)==(v['statement'],v['body'])
   assert not any('unknown identifier' in m['data'] for m in v.get('messages',[])),s
   d[a].append(int(v['ok']))
   trials.append(dict(pid=pid,fold=r['fold'],method=a,key=key,ok=int(v['ok']),seconds=v['seconds'],atoms=j['size'],hints=len(j['hints'] or []),unsupported=int('unsupported' in j),timeout=int(v.get('timeout',False))))
 save('replication',trials)
 for a in d:
  sel=[r for r in trials if r['method']==a]
  metrics.append(dict(method=a,solved=sum(d[a]),count=len(sel),atoms=sum(x['atoms'] for x in sel),seconds=sum(x['seconds'] for x in sel),unsupported=sum(x['unsupported'] for x in sel),timeouts=sum(x['timeout'] for x in sel),**{f'fold{i}':sum(x['ok'] for x in sel if x['fold']==i) for i in range(3)}))
  for b in d:
   if a!=b:tests.append(dict(method=a,ref=b,**test(d[a],d[b])))
 holm([r for r in tests if (r['method'],r['ref'])!=('failed4','hand4')])
 for r in tests:r.setdefault('p_holm',None)
 save('replication_summary',metrics);save('replication_tests',tests)
 for r in metrics:print(r)
 print('primary',next(r for r in tests if (r['method'],r['ref'])==('failed4','hand4')))
def stats():
 for folder in ['checks','audits']:
  paths=list((W/folder).glob('*.json'))
  print(folder,len(paths),'successes',sum(read(p)['ok'] for p in paths),'timeouts',sum(bool(read(p).get('timeout')) for p in paths))
 assert {p.stem for p in (W/'checks').glob('*.json') if read(p)['ok']}=={p.stem for p in (W/'audits').glob('*.json')}
if __name__=='__main__':
 verifydata();summarize()
 if 'audit' in sys.argv:audit();stats()
