from analyze import *
from score import weights
def run_clean():
 detail=list(csv.DictReader(open('detail.csv')))
 clean={r['pid'] for r in detail if r['clean']=='True'}
 methods=defaultdict(dict)
 for group in [list(csv.DictReader(open('replication.csv'))),detail]:
  for x in group:methods[x['method']][x['pid']]=int(x['ok'])
 old=sum([read(R/p/'protocol.json')['rows'] for p in ['phase3b','phase3c','phase4']],[])+read(R/'aware/plan.json')['rows']
 old={fingerprint(r) for r in old if target(r) and '/' not in target(r)[1]}-{None}
 dev={fingerprint(r) for r in rows(3)+rows(4)}-{None}
 sig=[fingerprint(r) for r in get()]
 print('old matches',sum(k in old for k in sig),'dev',sum(k in dev for k in sig),'both',sum(k in old&dev for k in sig),'missing',sig.count(None))
 out=[];tests=[]
 for label,ids in [('clean',sorted(clean)),('all',sorted(methods['dsos']))]:
  for a in methods:
   out.append(dict(subset=label,method=a,n=len(ids),wins=sum(methods[a][p] for p in ids)))
   if a not in ['full','strict','failed4','union']:continue
   for b in ['dsos','hand4','wide','geometry','passed']:
    tests.append(dict(subset=label,method=a,ref=b,**test([methods[a][p] for p in ids],[methods[b][p] for p in ids])))
 save('clean_results',out);save('clean_tests',holm(tests))
if __name__=='__main__':run_clean()
