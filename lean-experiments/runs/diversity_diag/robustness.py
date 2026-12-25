"""Separate complete compiler failures from administrative failures for description only."""
import numpy as np
from harvest import load,csvout
from metrics import corpus,stats
from diagnose import test,holm
from controls import anchored

def main():
    groups=load()
    repeat=[];contrasts=[]
    for c,g in groups.items():
        if max(map(len,g.values()))<2:continue
        for which in ['all','compiler_only']:
            # This sensitivity conditions on outcomes. Never pass this pool into ranking.
            h={p:[d for d in ds if which=='all' or d['status'] in ('failed','solved')] for p,ds in g.items()}
            if max(map(len,h.values()))<2:continue
            per={};counts={}
            for p,q in corpus(h):
                if which=='compiler_only':
                    for key,v in anchored(q,h[p],None,'all'):
                        per.setdefault(key,[]).append(v)
                for k,matrix in q.eq.items():
                    for i in range(1,q.m):
                        prior=matrix[i,:i][q.y[:i]==0]
                        if np.isfinite(prior).any():
                            for tag in ['any','FP' if q.y[i] else 'FF']:
                                counts.setdefault((k,tag),[]).append(np.nanmax(prior))
            for (k,tag),vs in counts.items():
                repeat.append(dict(corpus=c,filter=which,metric=k,transition=tag,n=len(vs),hits=int(sum(vs)),rate=np.mean(vs)))
            for k,vs in per.items():
                ff,fp=np.array(vs).T
                contrasts.append(dict(corpus=c,metric=k,n=len(vs),FF=ff.mean(),FP=fp.mean(),**test(fp-ff)))
    holm(contrasts)
    csvout('complete_core',contrasts)
    csvout('ordered_retries',repeat)
if __name__=='__main__':main()
