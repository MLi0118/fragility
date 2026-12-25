"""If a library extended a DSOS proof search, verify the chosen supports minus
each extra class. This tests exact script dependence, not all possible proofs."""
from distill import *
def variants():
 plan=read(W/'replicate.json')
 libs=dictionaries()
 for r in get():
  a=plan[r['problem_id']]
  if a['dsos']['hints']:continue
  for label in ['failed4','passed4','full']:
   if not a[label]['hints']:continue
   names,_=target(r);sy=sp.symbols('v0:'+str(len(names)))
   hints=a[label]['hints']
   forms=[canonical(sp.Poly(expr(s,dict(zip(names,sy))),*sy).terms()) for s in hints]
   for form in sorted(set(forms)):
    if ispair(form):continue
    assert form in libs[label]
    keep=[s for s,m in zip(hints,forms) if m!=form]
    yield r,label,render('abcd',form),encode(r,hints),encode(r,keep)
def outcome(s,b):
 key=sha(s+'\n'+b)
 return key,int(read(W/'checks'/(key+'.json'))['ok'])
if __name__=='__main__':
 items=list(variants())
 verify([(r['statement'],b) for r,l,f,a,b in items],3)
 out=[]
 for r,l,f,a,b in items:
  orig,good=outcome(r['statement'],a)
  cut,bad=outcome(r['statement'],b)
  out.append(dict(pid=r['problem_id'],method=l,form=f,key=orig,removed=cut,success=good,after=bad,essential=good*(1-bad)))
 save('removal',out)
 print(Counter((r['method'],r['form']) for r in out if r['essential']))
