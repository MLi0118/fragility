"""Extra checks of where the portfolio effect comes from. No policy tuning."""
import csv,itertools
import numpy as np
from collections import Counter
from harvest import csvout,load,OUT
from metrics import corpus
from diagnose import test
from controls import alternate,model,source

def main():
    pools=load()
    bysrc=[];peers=[]
    for c in ('4.portfolio4','4.portfolio6'):
        g=pools[c]
        for pid,q in corpus(g):
            ds=g[pid]
            split='workbook' if pid.startswith("lean_workbook") else "valid"
            switch=alternate(q,ds,model)[0]
            bysrc.append(dict(corpus=c,pid=pid,split=split,switch=switch,
                               deepseek=max(q.y[2:4]),goedel=max(q.y[:2]),
                               random=1-(q.m-q.y.sum())*(q.m-q.y.sum()-1)/(q.m*(q.m-1))))
            if not 0<q.y.sum()<q.m-1:continue
            for key in ['tfidf','jaccard','open1','open2']:
                mat=q.eq[key] if key in q.eq else q.sim[key]
                unstrat=[];strat=[];paired=[]
                for i in np.flatnonzero(q.y==0):
                    available=np.isfinite(mat[i])&(np.arange(q.m)!=i)
                    if key in q.sim:
                        valid=np.array([bool(x) for x in (q.h if key=='jaccard' else q.lex)])
                        available &= valid&valid[i]
                    def gap(mask):
                        ff=mat[i,mask&(q.y==0)]
                        fp=mat[i,mask&(q.y==1)]
                        if len(ff) and len(fp):return fp.mean()-ff.mean()
                    overall=gap(available)
                    if overall is None:continue
                    unstrat.append(overall)
                    for src in sorted(set(map(source,ds))):
                        v=gap(available&np.array([source(d)==src for d in ds]))
                        if v is not None:strat.append(v)
                if strat:peers.append(dict(corpus=c,pid=pid,metric=key,
                                    unadjusted=np.mean(unstrat),controlled=np.mean(strat)))
    output=[]
    for c in ['4.portfolio4','4.portfolio6']:
        for split in ['workbook','valid','both']:
            arr=[r for r in bysrc if r['corpus']==c and (split=='both' or split==r['split'])]
            for k in ('random','deepseek','goedel'):
                output.append(dict(corpus=c,split=split,comparison='switch minus '+k,n=len(arr),
                    switch=sum(r['switch'] for r in arr),reference=sum(r[k] for r in arr),
                    **test([r['switch']-r[k] for r in arr])))
        for k in ('tfidf','jaccard','open1','open2'):
            sub=[r for r in peers if r['corpus']==c and r['metric']==k]
            for tag in ('unadjusted','controlled'):
                output.append(dict(corpus=c,split='both',comparison=k+'_'+tag,n=len(sub),**test([r[tag] for r in sub])))
    csvout('stratified',output)
    csvout('source_problem',peers)
if __name__=='__main__':main()
