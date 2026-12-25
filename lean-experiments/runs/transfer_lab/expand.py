from pool import *
import ast,math,sympy as sp,numpy as np
from scipy.optimize import linprog
from scipy.sparse import csc_matrix
from functools import lru_cache
def expr(s,V):
 def rec(x):
  if isinstance(x,ast.Constant) and type(x.value)==int and x.value<100000:return sp.Integer(x.value)
  if isinstance(x,ast.Name):return V[x.id]
  if isinstance(x,ast.UnaryOp) and isinstance(x.op,ast.USub):return -rec(x.operand)
  if isinstance(x,ast.BinOp):
   a,b=rec(x.left),rec(x.right)
   if isinstance(x.op,ast.Add):return a+b
   if isinstance(x.op,ast.Sub):return a-b
   if isinstance(x.op,ast.Mult):return a*b
   if isinstance(x.op,ast.Pow) and isinstance(x.right,ast.Constant) and 0<=b<=16:return a**b
  raise ValueError
 return rec(ast.parse(s.strip().replace('^','**'),mode='eval').body)
def mine():
 lib=[Counter(),Counter()]
 for r in archived():
  if r['model']!='3c' or r['cap']!=1536 or not r['b']:continue
  text=re.sub('--[^\n]*','',r['b'])
  # Only collect integer polynomial expressions. No model text executes.
  for s in set(re.findall(r'\b(?:sq_nonneg|pow_two_nonneg)\s*\(([a-zA-Z0-9 +*^\-]+)\)',text)):
   names=list(dict.fromkeys(re.findall('[a-zA-Z]',s)))
   if not 1<=len(names)<=4 or len(s)>58:continue
   sy=sp.symbols('v0:'+str(len(names)))
   try:p=sp.Poly(expr(s,dict(zip(names,sy))),*sy)
   except Exception:continue
   if p.total_degree()>6 or len(p.terms())<2:continue
   lib[r['raw']][tuple((m,int(c)) for m,c in p.terms())]+=1
 return [list(sorted(c,key=lambda k:(-c[k],k))) for c in lib]
def mono(n,d):
 if n==1:yield (d,);return
 for i in range(d+1):
  for t in mono(n-1,d-i):yield (i,)+t
def normalize(t):
 g=math.gcd(*(int(c) for _,c in t))
 if not g:return ()
 return tuple(sorted((m,int(c)//g) for m,c in t if c))
def poly(r):
 names,e=target(r)
 sy=sp.symbols('v0:'+str(len(names)))
 while e.startswith('(') and e.endswith(')') and e.split('≤')[0].split('≥')[0].count('(')>e.split('≤')[0].split('≥')[0].count(')'):
  e=e[1:-1].strip()
 a,b=[expr(t,dict(zip(names,sy))) for t in re.split('[≤≥]',e)]
 return sp.Poly(a-b if '≥' in e else b-a,*sy)
def square(t):
 q=Counter()
 for u,c in t:
  for v,k in t:q[tuple(a+b for a,b in zip(u,v))]+=c*k
 return {m:c for m,c in q.items() if c}
def render(names,t):
 parts=[]
 for m,c in t:
  factors=[x if a==1 else f'{x}^{a}' for x,a in zip(names,m) if a]
  if abs(c)!=1 or not factors:factors.insert(0,str(abs(c)))
  parts.append((' - ' if c<0 else ' + ')+' * '.join(factors))
 return ''.join(parts).strip().lstrip('+').strip()
def optimize(atoms,target):
 keys={k:i for i,k in enumerate(set(target).union(*[set(q) for q in atoms.values()]))}
 rhs=np.zeros(len(keys))
 for m,c in target.items():rhs[keys[m]]=c
 i=[];j=[];v=[]
 for col,q in enumerate(atoms.values()):
  for m,c in q.items():i.append(keys[m]);j.append(col);v.append(c)
 if not v:return None
 mat=csc_matrix((v,(i,j)),shape=(len(keys),len(atoms)))
 ans=linprog([sum(c*c for m,c in a) for a in atoms],A_eq=mat,b_eq=rhs,bounds=(0,None),method='highs',options={'time_limit':3})
 if not ans.success:return None
 result=[a for a,w in zip(atoms,ans.x) if w>1e-8]
 return result if len(result)<=30 else None
def generate(r,libs):
 names,e=target(r);n=len(names)
 try:p=poly(r)
 except (SyntaxError,KeyError,ValueError):return {k:dict(size=0,hints=None,unsupported=True) for k in "dsos failed passed both all triples ds_failed ds_passed weighted symbolic combined".split()}
 q={m:int(c) for m,c in p.terms()}
 d=p.total_degree()//2;lo=min(map(sum,q))//2
 limits=[max(m[i] for m in q)//2 for i in range(n)]
 M=sorted(m for deg in range(lo,d+1) for m in mono(n,deg) if all(j<=k for j,k in zip(m,limits)))
 if len(M)>100:M=sorted(M,key=lambda m:tuple(2*a for a in m) not in q)[:100]
 def add(dic,t):
  t=normalize(t)
  if t and t[0][1]<0:t=tuple((m,-c) for m,c in t)
  if t and t not in dic:dic[t]=square(t)
 base={}
 for u in M:add(base,[(u,1)])
 dsos=base.copy()
 for u,v in itertools.combinations(M,2):
  for k in [1,-1]:add(dsos,[(u,1),(v,k)])
 base_m=set(M)
 arms={'dsos':dsos}
 for label,lib in zip(['failed','passed'],libs):
  dic=base.copy()
  for form in lib:
   num=len(form[0][0])
   for perm in itertools.permutations(range(n),num):
    t=[]
    for a,c in form:
     arr=[0]*n
     for j,k in zip(perm,a):arr[j]=k
     if tuple(arr) not in base_m:break
     t.append((tuple(arr),c))
    else:add(dic,t)
    if len(dic)-len(base)>=100:break
   if len(dic)-len(base)>=100:break
  arms[label]=dic
 arms['both']={**arms['failed'],**arms['passed']}
 arms['all']={**dsos,**arms['both']}
 # data-free alternative, include signed triples if compact
 extra=dsos.copy()
 if len(M)<=20:
  for u,v,w in itertools.combinations(M,3):
   for a,b in itertools.product([-1,1],repeat=2):add(extra,[(u,1),(v,a),(w,b)])
 arms['triples']=extra
 arms['ds_failed']={**dsos,**arms['failed']}
 arms['ds_passed']={**dsos,**arms['passed']}
 weighted=dsos.copy()
 if len(M)<=35:
  for u,v in itertools.combinations(M,2):
   for a,b in itertools.product(range(1,6),repeat=2):
    if math.gcd(a,b)==1:
     for sign in [-1,1]:add(weighted,[(u,a),(v,b*sign)])
 arms['weighted']=weighted
 arms['symbolic']={**weighted,**extra}
 arms['combined']={**arms['symbolic'],**arms['both']}
 out={}
 for key,atoms in arms.items():
  cert=optimize(atoms,q)
  out[key]=dict(size=len(atoms),hints=None if cert is None else [render(names,t) for t in cert])
 return out

if __name__=='__main__':
 libs=mine()
 for label,lib in zip(['failed','passed'],libs):
  write(W/(label+'.json'),[[[list(m),c] for m,c in t] for t in lib])
 from evaluate import todo,run,audit
 for fold in [3,4]:
  print('fold',fold,len(rows(fold)))
  plan={r['problem_id']:generate(r,libs) for r in rows(fold)}
  if fold==4:
   for pid,d in read(W/'plan.json').items():
    assert all(plan[pid][k]==v for k,v in d.items())
  write(W/f'extended{fold}.json',plan)
  verify([(r['statement'],b) for r,arm,b in todo(fold)])
  run(fold)
 audit()
