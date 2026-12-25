from final import *
def fingerprint(r):
 try:
  p=poly(r);c=canonical(p.terms())
  return sha(str(c)) if c else None
 except Exception:return None
def run():
 plan=read(W/'match.json');z=list(get());trials=[];out=[];tests=[]
 old=sum([read(R/p/'protocol.json')['rows'] for p in ['phase3b','phase3c','phase4']],[])+read(R/'aware/plan.json')['rows']+rows(3)+rows(4)
 seen={fingerprint(r) for r in old if target(r) and '/' not in target(r)[1]}
 seen.discard(None);multi=0
 for r in sorted(z,key=lambda r:sha(r['problem_id'])):
  pid=r['problem_id'];sig=fingerprint(r);clean=sig is not None and sig not in seen
  if sig and sig in seen:multi+=1
  if sig:seen.add(sig)
  for a,d in plan[pid].items():
   s=r['statement'];b=encode(r,d['hints']);key=sha(s+'\n'+b)
   v=read(W/'checks'/(key+'.json'));assert (s,b)==(v['statement'],v['body'])
   assert not any('unknown identifier' in m['data'] for m in v.get('messages',[])),pid
   trials.append(dict(pid=pid,method=a,fold=r['fold'],sig=sig,clean=clean,key=key,ok=int(v['ok']),lean=v['seconds'],search=d['elapsed'],atoms=d['size'],hints=len(d['hints'] or []),timeout=v.get('timeout',False)))
 print('repeated normalized polynomials',multi)
 save('detail',trials)
 for subset in ['all','clean']:
  g=defaultdict(list)
  for x in trials:
   if subset=='all' or x['clean']:g[x['method']].append(x)
  for method,rs in g.items():
   stats=dict(subset=subset,method=method,n=len(rs),wins=sum(r['ok'] for r in rs),timeouts=sum(r['timeout'] for r in rs),lp_terms=sum(r['atoms'] for r in rs),
             lean_s=sum(r['lean'] for r in rs),proposal_s=sum(r['search'] for r in rs),**{f'f{j}':sum(r['ok'] for r in rs if r['fold']==j) for j in range(3)})
   out.append(stats)
   if method in ['full','strict','union']:
    for b,ref in g.items():
     if b==method:continue
     assert [r['pid'] for r in rs]==[r['pid'] for r in ref]
     tests.append(dict(subset=subset,method=method,ref=b,**test([r['ok'] for r in rs],[r['ok'] for r in ref])))
 save('match_summary',out);save('match_tests',holm(tests))
if __name__=='__main__':run()
