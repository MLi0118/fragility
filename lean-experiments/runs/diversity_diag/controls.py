"""Exploratory source controls and failure-anchored tests."""
from collections import defaultdict
import csv
import numpy as np
from harvest import OUT,load,csvout
from diagnose import test,holm
from metrics import corpus

def source(d):return d['source'].split('/')[0]
def model(d):return source(d).replace('concise','goedel')
def alternate(q,ds,fn):
    E=np.zeros(3)
    for i,d in enumerate(ds):
        opt=[k for k,x in enumerate(ds) if fn(x)!=fn(d)]
        E += [q.y[i]+(1-q.y[i])*q.y[opt].mean(),2-q.y[i],
              q.n[i]+(1-q.y[i])*q.n[opt].mean()]
    return E/q.m

def anchored(q,ds,condition,mode):
    for k in ('tfidf','jaccard','open1','open2','edit','bigram'):
        mat=q.eq[k] if k in q.eq else q.sim[k]
        block=[]
        for i,y in enumerate(q.y):
            if y or (mode=='gate' and i!=0):continue
            buckets=defaultdict(lambda:[[],[]])
            for l,other in enumerate(ds):
                if i==l or not np.isfinite(mat[i,l]):continue
                if k not in q.eq:
                    seq=q.lex if k=='tfidf' else q.h
                    if min(len(seq[i]),len(seq[l]))<(2 if k=='bigram' else 1):continue
                if condition=='both_eos' and (q.proxy[i]<1 or q.proxy[l]<1):continue
                if condition=='different_source' and source(ds[i])==source(other):continue
                b=source(other) if condition in ('source','both_eos','different_source') else '*'
                buckets[b][q.y[l]].append(mat[i,l])
            vals=[[np.mean(ff),np.mean(fp)] for ff,fp in buckets.values() if ff and fp]
            if vals:block.append(np.mean(vals,axis=0))
        if block:yield k,np.mean(block,axis=0)

def main():
    pools=load()
    per=defaultdict(dict)
    for x in csv.DictReader((OUT/'policy_problem.csv').open()):
        if x["B"]=="2":per[x['corpus'],x['pid']][x['policy']]=float(x['solved'])
    comparisons=[];distance=[];switch=[]
    for c in ['4.portfolio4','4.portfolio6','4.prompt4','3B.with_gate','4.goedel.retry4gate','4.deepseek.retry4gate']:
        groups=pools[c]
        gate='gate' in c
        data=defaultdict(list)
        for pid,q in corpus(groups):
            ds=groups[pid]
            if not gate:
                for label,fn in [('switch_model',model),('switch_source',source)]:
                    if len(set(map(fn,ds)))<2:continue
                    score,calls,tokens=alternate(q,ds,fn)
                    switch.append(dict(corpus=c,pid=pid,policy=label,mixed=0<sum(q.y)<q.m,
                                       solved=score,calls=calls,tokens=tokens))
            for cond in (['gate'] if gate else ['source','both_eos','different_source']):
                for metric,v in anchored(q,ds,cond,'gate' if gate else 'all'):
                    data[cond,metric].append(v)
        for (cond,metric),vs in data.items():
            f,p=np.array(vs).T
            distance.append(dict(corpus=c,condition=cond,metric=metric,n=len(vs),FF=f.mean(),FP=p.mean(),**test(p-f)))
        for policy in ('switch_model','switch_source'):
            for subset in ('all','mixed'):
                rr=[r for r in switch if r["corpus"]==c and r['policy']==policy and (subset=='all' or r['mixed'])]
                if not rr:continue
                wins=sum(r["solved"] for r in rr)
                for ref in ('random','norm_dedup','skeleton_dedup','short','long','far_tfidf','far_jaccard','far_edit','far_bigram','proxy','proxy_mmr_0.5'):
                    delta=[r['solved']-per[c,r['pid']][ref] for r in rr]
                    comparisons.append(dict(corpus=c,policy=policy,scope=subset,n=len(rr),solves=wins,rate=wins/len(rr),
                        calls_per_solve=sum(r["calls"] for r in rr)/wins,tokens_per_solve=sum(r['tokens'] for r in rr)/wins,
                        reference=ref,**test(delta)))
    for key,records in [('controls_core',distance),('controls_switch',comparisons)]:
        holm(records);csvout(key,records)
    csvout('switch_problem',switch)

if __name__=='__main__':main()
