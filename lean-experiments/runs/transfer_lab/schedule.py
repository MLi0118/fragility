"""Full-stream, retrospective verifier replay. No observed verifier output enters X."""
from pool import *
from evaluate import save
from score import test,holm,weights
import numpy as np
from sklearn.ensemble import ExtraTreesRegressor,ExtraTreesClassifier
from collections import defaultdict
def raw(r):
 p=r['pid'];i=r['idx'];m=r['model']
 if m=='3c':return read(R/'phase3c/raw'/f'{p}.json')['draws'][i]['raw']
 return read(R/'phase4'/m/'raw'/p/('ab'[i]+'.json'))['raw']
def feature(r):
 s=fields(r['s'])[1];t=raw(r).split('```')[0]
 code=re.sub(r'--[^\n]*','',t)
 tokens=re.findall(r'\w+|[^\s\w]',code)
 X=[len(s),len(code),len(t),len(tokens),len(set(tokens)),r['n'],int(r['stopped']),max(map(len,t.split('\n'))),len(t.splitlines()),len(set(t.splitlines()))]
 for txt in [s,code]:
  X.extend(txt.count(c) for c in ['ℝ','ℤ','ℕ','∑','∀','∃','≤','≥','∣','_','=',':','^','*','+','/','→','√','(',')'])
 X.extend(code.count(c) for c in ['nlinarith','linarith','norm_num','ring','simp','aesop','field_simp','exact','rw','have','calc','intro','apply','omega','decide','ext','try','first','<;>','positivity','by','contradiction','cases','suffices','·'])
 return X
def predict():
 z=[r for r in archived() if r['cap']==1536]
 train=[r for r in z if r['model']=='3c']
 target=[r for r in z if r['model']!='3c']
 assert {template(fields(r['s'])[1]) for r in train}.isdisjoint({template(fields(r['s'])[1]) for r in target})
 X=np.array([feature(r) for r in train]);Y=np.array([feature(r) for r in target])
 conf=dict(n_estimators=200,min_samples_leaf=5,random_state=7331,n_jobs=1)
 p=ExtraTreesClassifier(**conf).fit(X,[r['raw'] for r in train]).predict_proba(Y)[:,1]
 d=ExtraTreesRegressor(**conf).fit(X,np.log(np.maximum(.01,[r['seconds'] for r in train]))).predict(Y)
 z=[]
 for r,x,a,b in zip(target,Y,p,d):
  z.append(dict(pid=r['pid'],model=r['model'],split=r['split'],i=r['idx'],passflag=r['raw'],observed=max(.001,r['seconds']),short=-r['n'],chars=-int(x[1]),confidence=a,fast=-b,ratio=a/np.exp(b)))
 save('predictions',z)
 return z
def replay(order,deadline,limit):
 elapsed=0.
 for r in order:
  available=min(limit,deadline-elapsed)
  cost=r['observed']
  elapsed+=min(cost,available)
  if cost<=available+1e-10 and r['passflag']:return 1.,elapsed
  if elapsed>=deadline:break
 return 0.,elapsed
def main():
 z=predict();res=[];tests=[]
 for arm in ['goedel','concise','deepseek','all']:
  groups=defaultdict(list)
  for r in z:
   if arm in (r['model'],'all'):groups[r['pid']].append(r)
  assert len(groups)==240
  for budget in [1,3,10,30,1e5]:
   k=6 if arm=='all' else 2
   measures=defaultdict(list)
   for pid,group in sorted(groups.items()):
    assert len(group)==k
    scores={a:np.array(replay(sorted(group,key=lambda x:(-x[a],sha(str((pid,x['i'],x['model']))))),budget,budget)) for a in ['short','chars','confidence','fast','ratio']}
    scores['fifo']=replay(group,budget,budget)
    scores['random']=np.mean([replay(p,budget,budget) for p in itertools.permutations(group)],0)
    scores['short_split']=replay(sorted(group,key=lambda r:-r['short']),budget,budget/k)
    for a,b in scores.items():measures[a].append(b)
   for a,v in measures.items():
    win,cost=np.array(v).T
    res.append(dict(arm=arm,budget=budget,policy=a,solves=sum(win),seconds=sum(cost),per_solve=sum(cost)/sum(win)))
    if a!='ratio':continue
    for ref in ['fast','short','confidence','chars','random','short_split']:
     wr,cr=np.array(measures[ref]).T
     val=100*(1-(weights(len(win))@cost)/(weights(len(win))@cr))
     tests.append(dict(arm=arm,budget=budget,policy=a,ref=ref,saved=100*(1-sum(cost)/sum(cr)),save_lo=np.percentile(val,2.5),save_hi=np.percentile(val,97.5),**test(win,wr)))
 save('schedules',res);save('schedule_tests',holm(tests))
if __name__=='__main__':main()
