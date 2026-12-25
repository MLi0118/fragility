"""Estimate the benefit of letting a verifier keep running after a deadline.
This replay assumes a cost-free interrupt and one pre-generated proof at a time."""
from schedule import *
def run():
 rows=[r for r in archived() if r['cap']==1536]
 x=np.array([feature(r) for r in rows]);y=np.array([r['raw'] for r in rows])
 duration=np.array([max(.001,r['seconds']) for r in rows])
 source=np.array([r['model']=='3c' for r in rows])
 out=[];tests=[]
 for t in [1,3,10]:
  train=source&(duration>t)
  clf=ExtraTreesClassifier(min_samples_leaf=5,n_estimators=200,random_state=110,n_jobs=1)
  prob=clf.fit(x[train],y[train]).predict_proba(x)[:,1]
  reg=ExtraTreesRegressor(min_samples_leaf=5,n_estimators=200,random_state=110,n_jobs=1)
  cost=reg.fit(x[train],np.log(.01+duration[train]-t)).predict(x)
  for m in ['goedel','deepseek','concise']:
   g=np.array([i for i,r in enumerate(rows) if r['model']==m])
   assert all(rows[i]['pid']==rows[j]['pid'] for i,j in g.reshape(-1,2))
   for frac in [.25,.5,.75]:
    z=g[duration[g]>t];n=round(len(z)*frac)
    vals={}
    for a,score in [('learned',prob/np.exp(cost)),('p',prob),('fast',-cost),('short',-x[:,5]),('chars',-x[:,1]),('none',None),('all',None)]:
     extend=np.zeros(len(y),bool)
     if a=='all':extend[z]=True
     if score is not None:extend[z[np.argsort(-score[z],kind='stable')[:n]]]=True
     wins=y[g]*((duration[g]<=t)|extend[g])
     actual=np.where(extend[g],duration[g],np.minimum(t,duration[g]))
     counts=wins.reshape(-1,2).max(1)
     vals[a]=counts
     out.append(dict(model=m,cut=t,frac=frac,method=a,late=len(z),extended=extend.sum(),solved=counts.sum(),passing=wins.sum(),seconds=actual.sum()))
    for ref in ['p','fast','short','chars']:
     tests.append(dict(model=m,cut=t,frac=frac,ref=ref,**test(vals['learned'],vals[ref])))
 save('deadlines',out);save('deadline_tests',holm(tests))
if __name__=='__main__':run()
