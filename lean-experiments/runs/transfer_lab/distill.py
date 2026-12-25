from expand import *
from evaluate import save
from score import test,holm
from collections import defaultdict
def norm(t):
 t=normalize(t)
 return tuple((m,-c) for m,c in t) if t and t[0][1]<0 else t
def canonical(t):
 used=[i for i in range(len(t[0][0])) if any(m[i] for m,c in t)]
 return min(norm([(tuple(m[i] for i in order),c) for m,c in t]) for order in itertools.permutations(used))
def ispair(t):
 return len(t)==1 or (len(t)==2 and all(abs(c)==1 for m,c in t))
def rank(label):
 lib=[tuple((tuple(m),c) for m,c in t) for t in read(W/f'{label}.json')]
 catalog=list(dict.fromkeys(canonical(t) for t in lib if not ispair(t)))
 freq=Counter()
 for f in [3,4]:
  plan=read(W/f'extended{f}.json')
  for r in rows(f):
   d=plan[r['problem_id']]
   if d['dsos']['hints']:continue
   names,_=target(r);sy=sp.symbols('v0:'+str(len(names)))
   hits=set()
   for s in d['ds_'+label]['hints'] or []:
    t=sp.Poly(expr(s,dict(zip(names,sy))),*sy).terms()
    if not ispair(t):hits.add(canonical(t))
   assert hits<=set(catalog)
   freq.update(hits)
 return sorted(catalog,key=lambda t:-freq[t])[:4],catalog[:4],catalog
def hand():
 sy=sp.symbols('x y z')
 return [canonical(sp.Poly(p,*sy).terms()) for p in [(sy[0]-sy[1])**2,sy[0]+sy[1]-2*sy[2],sy[0]+sy[1]-2,sy[0]+sy[1]-sy[2]]]
def dictionaries():
 fail,pop,f=rank('failed')
 passed,_,p=rank('passed')
 return {'dsos':[],'failed4':fail,'passed4':passed,'popular4':pop,'hand4':hand(),'full':list(dict.fromkeys(f+p)),'wide':[]}
def propose(r,libs):
 names,e=target(r);n=len(names)
 try:p=poly(r)
 except (SyntaxError,KeyError,ValueError):return {k:dict(size=0,hints=None,unsupported=True) for k in libs}
 q={m:int(c) for m,c in p.terms()}
 d=p.total_degree()//2;lo=min(map(sum,q))//2
 limits=[max(m[i] for m in q)//2 for i in range(n)]
 M=[m for deg in range(lo,d+1) for m in mono(n,deg) if all(j<=k for j,k in zip(m,limits))]
 if len(M)>100:M=sorted(M,key=lambda m:tuple(2*a for a in m) not in q)[:100]
 S=set(M);base={}
 def add(dic,t):
  key=norm(t)
  if key and key not in dic:dic[key]=square(key)
 for u in M:add(base,[(u,1)])
 for u,v in itertools.combinations(M,2):
  for k in [1,-1]:add(base,[(u,1),(v,k)])
 result={};common=optimize(base,q)
 def output(dic,t):
  return dict(size=len(dic),hints=None if t is None else [render(names,a) for a in t])
 for k,lib in libs.items():
  if common is not None or k=='dsos':
   result[k]=output(base,common);continue
  dic=base.copy()
  for form in lib:
   for perm in itertools.permutations(range(n),len(form[0][0])):
    t=[]
    for m,c in form:
     a=[0]*n
     for i,b in zip(perm,m):a[i]=b
     if tuple(a) not in S:break
     t.append((tuple(a),c))
    else:add(dic,t)
  if k=='wide':
   if len(M)<=35:
    for u,v in itertools.combinations(M,2):
     for a,b in itertools.product(range(1,6),repeat=2):
      if math.gcd(a,b)==1:
       for sign in [-1,1]:add(dic,[(u,a),(v,sign*b)])
   if len(M)<=20:
    for u,v,w in itertools.combinations(M,3):
     for a,b,c in [(1,1,1),(1,1,2),(1,2,1),(2,1,1)]:
      for i,j in itertools.product([-1,1],repeat=2):add(dic,[(u,a),(v,b*i),(w,c*j)])
  cert=optimize(dic,q) if len(dic)>len(base) else None
  result[k]=output(dic,cert)
 return result
def encode(r,h):
 b=body(h or [])
 return b.replace('  intros\n','  intro '+' '.join(target(r)[0])+'\n') if '∀' in r['statement'] else b
def get():
 for fold in [0,1,2]:
  for r in rows(fold):yield r
def run():
 libs=dictionaries()
 for a,t in libs.items():print(a,len(t),[render('abcd',x) for x in t[:4]])
 write(W/'library.json',{a:[[[list(m),int(c)] for m,c in t] for t in lib] for a,lib in libs.items()})
 z=list(get());assert len({r['template_sha'] for r in z+rows(3)+rows(4)})==len(z+rows(3)+rows(4))
 plan={}
 for i,r in enumerate(z):
  plan[r['problem_id']]=propose(r,libs)
  if i%60==0:print('planned',i)
 write(W/'replicate.json',plan)
 verify([(r['statement'],encode(r,j['hints'])) for r in z for j in plan[r['problem_id']].values()],6)
if __name__=='__main__':run()
