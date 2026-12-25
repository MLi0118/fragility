import csv
from collections import defaultdict
import numpy as np
from harvest import R,csvout,j
from diagnose import weights

def rows():
    for model in ['3C','4.goedel','4.deepseek']:
        grp=defaultdict(dict)
        if model=='3C':
            for r in csv.DictReader((R/'phase3c/episodes.csv').open()):
                if r["policy"] not in ('two','resume','adaptive'):continue
                key=(int(r['checkpoint']),1536-int(r['checkpoint']))
                for cost in ('tokens','total'):
                    grp[key,cost].setdefault((r['problem_id'],r['arm']),{})[r['policy']]=(int(r['solved']),float(r[cost]))
        else:
            for r in csv.DictReader((R/'phase4'/model.split('.')[1]/'episodes.csv').open()):
                key=(int(r['t']),int(r['budget']))
                grp[key,'tokens'][r['pid'],r['arm']]={k:(int(r[k]),float(r[k+'_tokens'])) for k in ('two','resume','adaptive')}
        for ((t,b),cost),g in grp.items():
            a=np.array([[v['two'],v['resume'],v['adaptive'],
                         max([v['two'],v['resume']],key=lambda x:(x[0],-x[1]))] for k,v in sorted(g.items())])
            assert len(set(k[0] for k in g))*2==len(g)
            n=len(a)//2
            wins,c=a.sum(0).T
            i=max((0,1),key=lambda i:(wins[i],-c[i]))
            gaps=(a[:,3,0]-a[:,i,0]).reshape(n,2).mean(1)
            lo,hi=np.percentile(weights(n)@gaps*100,[2.5,97.5])
            yield dict(corpus=model,n=n,replays=2*n,cut=t,remaining=b,cost=cost,
                restart=int(wins[0]),resume=int(wins[1]),learned=int(wins[2]),oracle=int(wins[3]),
                best_fixed=('restart','resume')[i],pp_over_best=100*gaps.mean(),lo_pp=lo,hi_pp=hi,
                pp_over_restart=100*(wins[3]-wins[0])/len(g),
                restart_per_solve=c[0]/wins[0],resume_per_solve=c[1]/wins[1],
                oracle_per_solve=c[3]/wins[3],saving_vs_best=1-c[3]*wins[i]/(c[i]*wins[3]),
                saving_vs_restart=1-c[3]*wins[0]/(c[0]*wins[3]))
if __name__=='__main__':csvout("oracle",rows())
