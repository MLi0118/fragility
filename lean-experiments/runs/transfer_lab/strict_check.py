"""If a library extended a DSOS proof search, verify the chosen supports minus
each extra class. This tests exact script dependence, not all possible proofs."""
from match import *
from evaluate import audit
def variants():
 plan=read(W/'match.json')
 libs=setup()
 base=read(W/'replicate.json')
 for r in get():
  a=plan[r['problem_id']]
  if base[r['problem_id']]['dsos']['hints']:continue
  for label in ['strict']:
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
 save('strict_removal',out)
 print(Counter((r['method'],r['form']) for r in out if r['essential']))

 clean={x['pid'] for x in csv.DictReader(open('detail.csv')) if x['clean']=='True'}
 print('essential',len({x['pid'] for x in out if x['pid'] in clean and x['essential']}))
 verify([(r['statement'],encode(r,[])) for r in get()],4)
 rows0=[]
 for r in get():
  pid=r['problem_id'];k,x=outcome(r['statement'],encode(r,[]))
  rows0.append(dict(pid=pid,key=k,ok=x,clean=pid in clean))
 print('plain all',sum(x['ok'] for x in rows0),'clean',sum(x['ok'] for x in rows0 if x['clean']))
 save('plain',rows0)
 audit()
 from final import stats
 stats()
