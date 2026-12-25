"""Does text help with a fixed source schedule? Does length beat an EOS flag?"""
from collections import defaultdict
import numpy as np
from harvest import load,csvout
from controls import model,alternate
from metrics import corpus, END
from rank import exact,random_base, cost
from diagnose import test,holm

def switched(q,ds):
    # Select the first draw uniformly. Select the second from the opposite
    # model, breaking ties uniformly. Score only after deciding what to submit.
    src=np.array([model(d) for d in ds])
    C=cost(q)
    for label,score in [('uniform',np.zeros((q.m,q.m))),('short',-q.n[None,:]+np.zeros((q.m,1))),
                        ('proxy',np.tile(q.proxy,(q.m,1))),('mmr',np.array(q.proxy)[None,:]-q.sim['tfidf']),
                        *((k,-s) for k,s in q.sim.items())]:
        out=np.zeros(4)
        for i in range(q.m):
            left=np.where(src!=src[i])[0]
            second=left[score[i,left]>=score[i,left].max()-1e-11]
            out[0]+=q.y[i]+(1-q.y[i])*q.y[second].mean()
            out[1:]+=C[i]+(1-q.y[i])*C[second].mean(axis=0)
        if label=='uniform':np.testing.assert_allclose((out/q.m)[:3],alternate(q,ds,model))
        yield label,out/q.m

def main():
    pools=load()
    rows=[];detail=[]
    for c in ['3A.restart','3B.restart','3B.four','3C','4.goedel','4.deepseek','4.prompt4','4.portfolio4','4.portfolio6']:
        data=defaultdict(list)
        for pid,q in corpus(pools[c]):
            vs={'random':random_base(q,min(2,q.m-1))}
            eos=np.array([float(bool(END.search(x))) for x in q.raw])
            for label,score in [('eos',eos),('short',-q.n),('proxy',np.array(q.proxy))]:
                vs[label]=exact(q,min(2,q.m-1),(label,score,None,None))[-1]
            if c.startswith('4.portfolio'):vs.update({'switch_'+k:v for k,v in switched(q,pools[c][pid])})
            for label,vsingle in vs.items():
                detail.append(dict(corpus=c,pid=pid,policy=label,B=min(2,q.m-1),solves=vsingle[0],
                    calls=vsingle[1],tokens=vsingle[2],mixed=0<q.y.sum()<q.m))
            for scope in ['all','mixed']:
                if scope=='mixed' and not 0<q.y.sum()<q.m:continue
                for k,x in vs.items():
                    data[scope,k].append(x)
        for (scope,k),vals in data.items():
            arr=np.array(vals)
            wins,calls,tokens,_=arr.sum(0)
            refs=['random']
            if k in ['short','proxy']:refs+=['eos']
            if k.startswith('switch_') and k!='switch_uniform':refs+=['switch_uniform']
            for ref in refs:
                rows.append(dict(corpus=c,scope=scope,B=min(2,q.m-1),policy=k,n=len(vals),solves=wins,
                    rate=wins/len(vals),calls_per_solve=calls/wins,tokens_per_solve=tokens/wins,
                    reference=ref,**test(arr[:,0]-np.array(data[scope,ref])[:,0])))
    holm(rows)
    csvout('specific',rows)
    csvout('specific_problem',detail)
if __name__=='__main__':main()
