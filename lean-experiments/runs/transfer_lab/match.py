from distill import *
def strictlib():
 solved={r["pid"] for r in archived() if r["model"]=="3c" and r["cap"]==1536 and r["raw"]}
 lib=[Counter(),Counter()]
 for r in archived():
  if r['model']!='3c' or r['cap']!=1536 or not r['b']:continue
  if r['pid'] in solved or r['status']!='failed':continue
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
def propose(r,libs):
 start=time.perf_counter()
 names,e=target(r);n=len(names)
 try:p=poly(r)
 except (SyntaxError,KeyError,ValueError):return {k:dict(size=0,hints=None,unsupported=True,elapsed=0) for k in list(libs)+['random1','random2','random3','simple','geometry','union']}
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
 fixed=time.perf_counter()-start
 for k,lib in libs.items():
  step=time.perf_counter()
  if common is not None or k=='dsos':
   result[k]=dict(**output(base,common),elapsed=fixed);continue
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
  if k=='full':full=dic
  if k=='wide':
   wide=dic
   build=time.perf_counter()-step
   budget=len(full)-len(base)
   extra=[a for a in wide if a not in base]
   for policy in ['random1','random2','random3','simple','geometry','union']:
    st=time.perf_counter()
    if policy=='union':match={**wide,**full}
    else:
     if policy.startswith('random'):
      import random
      choices=random.Random(policy+r['problem_id']).sample(extra,min(budget,len(extra)))
     elif policy=='simple':
      choices=sorted(extra,key=lambda a:(sum(abs(c) for m,c in a),len(a),a))[:budget]
     else:
      points=list(itertools.product((-1,0,1),repeat=n))
      values={m:np.prod(np.asarray(points,dtype=np.int64)**np.array(m),axis=1) for m in S.union(q)}
      zeros=sum(c*values[m] for m,c in q.items())==0
      Z={m:v[zeros] for m,v in values.items()}
      def score(a):
       v=sum(c*Z[m] for m,c in a)
       dot=sum(c*q.get(m,0) for m,c in wide[a].items())
       return (np.count_nonzero(v),-dot/math.sqrt(sum(c*c for c in wide[a].values())),a)
      choices=sorted(extra,key=score)[:budget]
     match=base.copy();match.update({a:wide[a] for a in choices})
    cert=optimize(match,q) if len(match)>len(base) else None
    result[policy]=dict(**output(match,cert),elapsed=fixed+build+time.perf_counter()-st+(fullbuild if policy=='union' else 0))
   step=time.perf_counter()-build
  if k=='full':fullbuild=time.perf_counter()-step
  cert=optimize(dic,q) if len(dic)>len(base) else None
  result[k]=dict(**output(dic,cert),elapsed=fixed+time.perf_counter()-step)
 for policy in ["random1","random2","random3","simple","geometry","union"]:result.setdefault(policy,result["wide"])
 return result
def setup():
 libs=dictionaries()
 strict=list(dict.fromkeys(canonical(t) for t in strictlib()[0] if not ispair(t)))
 print('strict classes',len(strict),'failed4 present',all(x in strict for x in libs['failed4']))
 return dict(full=libs['full'],wide=[],strict=strict,passed=rank('passed')[2],failed=rank('failed')[2])
if __name__=='__main__':
 libs=setup();z=list(get())
 prior=read(W/'replicate.json');plan={}
 for i,r in enumerate(z):
  pid=r['problem_id'];d=propose(r,libs)
  for a in ['full','wide']:
   assert d[a]['hints']==prior[pid][a]['hints'] and d[a]['size']==prior[pid][a]['size']
  plan[pid]=d
  if i%50==0:print(i)
 write(W/'match.json',plan)
 verify([(r['statement'],encode(r,j['hints'])) for r in z for j in plan[r['problem_id']].values()],4)
