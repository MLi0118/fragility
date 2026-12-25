from match import *
from evaluate import save
def main():
 z=[r for r in archived() if r['cap']==1536 and r['model']=='3c']
 solved={r['pid'] for r in z if r['raw']}
 source=[];forms=set()
 for r in z:
  if r['pid'] in solved or r['status']!='failed' or not r['b']:continue
  text=re.sub('--[^\n]*','',r['b'])
  for s in sorted(set(re.findall(r'\b(?:sq_nonneg|pow_two_nonneg)\s*\(([a-zA-Z0-9 +*^\-]+)\)',text))):
   names=list(dict.fromkeys(re.findall('[a-zA-Z]',s)))
   if not 1<=len(names)<=4 or len(s)>58:continue
   sy=sp.symbols('v0:'+str(len(names)))
   try:p=sp.Poly(expr(s,dict(zip(names,sy))),*sy)
   except Exception:continue
   if p.total_degree()>6 or len(p.terms())<2 or ispair(p.terms()):continue
   t=canonical(p.terms());forms.add(t)
   source.append(dict(pid=r['pid'],stream=r['idx'],form=render('abcd',t),literal=s,source=r['s']))
 assert set(setup()['strict'])==forms
 save('origins',source)
 print('strict',len(source),'hints from',len({x['pid'] for x in source}),'theorems',len({(x['pid'],x['stream']) for x in source}),'streams')
 for t in source:
  if t['form']=='1 - b - a':
   print(t);break
if __name__=='__main__':main()
