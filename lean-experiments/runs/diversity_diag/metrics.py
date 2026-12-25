"""Text-only Lean proxies. No compiler objects or parser outcomes used."""
import re
from functools import lru_cache
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
END=re.compile(r'(<\|im_end\|>|<\|endoftext\|>|<｜end▁of▁sentence｜>)$')
LEX=re.compile(r'"(?:[^"\\]|\\.)*"|[\w][\w\'!?]*|<;>|:=|=>|->|[^\s]')
HEAD=re.compile(r"[^\W\d][\w'!?]*")
SEP=re.compile(r'<;>|;|\bby\s+|=>\s+')
IGNORE={'by','_','then','else','with','in','where','at','fun','end'}
def uncomment(s):
    out=[];i=0;depth=0;quoted=False
    while i<len(s):
        c=s[i];two=s[i:i+2]
        if depth:
            if two=='/-':depth+=1;i+=2;continue
            if two=='-/':depth-=1;i+=2;continue
            if c=='\n':out.append(c)
        elif quoted:
            out.append(c)
            if c=='\\' and i+1<len(s):
                i+=1;out.append(s[i])
            elif c=='"':quoted=False
        elif two=='/-':
            depth=1;out.append(' ');i+=2;continue
        elif two=='--':
            end=s.find('\n',i)
            if end<0:break
            i=end;continue
        else:
            if c=='"':quoted=True
            out.append(c)
        i+=1
    return ''.join(out)

def tactics(code):
    clean=re.sub(r'"(?:[^"\\]|\\.)*"','""',code)
    heads=[]
    for line in clean.splitlines():
        if line.lstrip().startswith(('_ ','--')):continue
        for part in SEP.split(line):
            h=HEAD.match(part.lstrip(" \t·•|{}("))
            if h and h[0] not in IGNORE:heads.append(h[0])
    return tuple(heads)

@lru_cache(None)
def analyze(raw):
    s=END.sub('',raw)
    code=uncomment(re.sub(r'(?m)^\s*\x60{3}\s*\Z','',s))
    words=tuple(LEX.findall(code))
    h=tactics(code)
    proxy=.5*bool(END.search(raw))+.5*bool(h and not re.search(r'\b(?:sorry|admit|sorryAx)\b|\x60{3}|\ufffd',code))
    return ''.join(words),h,words,proxy

@lru_cache(60000)
def edit(a,b):
    # Myers bit-vector unit-cost edit distance on tactic heads.
    if len(b)>len(a):return edit(b,a)
    if not b:return float(bool(a))
    masks={}
    for i,c in enumerate(b):masks[c]=masks.get(c,0)|(1<<i)
    vp=-1;vn=0;d=len(b);top=1<<(d-1)
    for c in a:
        x=masks.get(c,0)|vn
        d0=(((x&vp)+vp)^vp)|x
        hp=vn|~(d0|vp)
        hn=d0&vp
        d+=bool(hp&top)-bool(hn&top)
        hp=(hp<<1)|1
        vp=(hn<<1)|~(d0|hp)
        vn=hp&d0
    return d/len(a)

def jacc(a,b):
    a,b=set(a),set(b)
    return len(a&b)/len(a|b) if a or b else 0.

def corpus(groups):
    docs=[analyze(d["raw"])[2] for ds in groups.values() for d in ds]
    if not any(docs):docs[0]=('empty',)
    vec=TfidfVectorizer(tokenizer=lambda x:x,preprocessor=None,token_pattern=None,lowercase=False,
                        ngram_range=(1,2),norm="l2",smooth_idf=True)
    X=vec.fit_transform(docs)
    pos=0
    for pid,ds in groups.items():
        m=len(ds)
        if m>=2:
            sub=X[pos:pos+m]
            yield pid,Pool(ds,(sub@sub.T).toarray())
        pos+=m

class Pool:
    def __init__(self,ds,tf):
        self.m=m=len(ds)
        self.n=np.array([d['n'] for d in ds],float)
        self.raw=[d['raw'] for d in ds]
        z=[analyze(r) for r in self.raw]
        self.norm,self.h,self.lex,self.proxy=map(list,zip(*z))
        self.val=None
        if all(d['value'] is not None for d in ds):
            v=np.array([d['value'] for d in ds])
            self.val=(v-v.min())/(np.ptp(v) or 1)
        self.sim=dict(tfidf=np.round(np.clip(tf,0,1),12))
        for name,fn in [('jaccard',jacc),('edit',lambda a,b:1-edit(a,b)),
                        ('bigram',lambda a,b:jacc(zip(a,a[1:]),zip(b,b[1:])))]:
            mat=np.zeros((m,m))
            for i in range(m):
                for k in range(i):
                    mat[k,i]=mat[i,k]=fn(self.h[i],self.h[k])
            self.sim[name]=np.round(mat,12)
        self.ids={'raw':self.raw,'norm':self.norm,'skeleton':self.h,
                  'open1':[x[:1] for x in self.h],'open2':[x[:2] for x in self.h]}
        self.eq={}
        for key,values in self.ids.items():
            minsize={'open1':1,'open2':2,'skeleton':1}.get(key,0)
            self.eq[key]=np.array([[int(a==b) if min(len(a),len(b))>=minsize else np.nan
                                    for b in values] for a in values])
        self.contact=np.array([int(d["status"] in ("solved","failed","resource_failure","censored","worker_limit","rejected")) for d in ds])
        self.y=np.array([d['ok'] for d in ds],int)

def stats(x):
    a=np.array(x,float);a=a[np.isfinite(a)]
    return (dict(n=len(a),mean=float(a.mean()),median=float(np.median(a)),p90=float(np.percentile(a,90)))
                 if len(a) else dict(n=0,mean=None,median=None,p90=None))

def audit(pool):
    n=pool.m
    i,j=np.triu_indices(n,1)
    y=pool.y
    ff=(y[i]+y[j]==0)
    fp=(y[i]+y[j]==1)
    out={}
    for k,mat in {**pool.eq,**pool.sim}.items():
        v=mat[i,j].copy()
        if k in pool.sim:
            valid=np.array([len(a)>=(2 if k=='bigram' else 1) for a in (pool.lex if k=='tfidf' else pool.h)])
            v[~(valid[i]&valid[j])]=np.nan
        for label,mask in [('all',np.ones(len(v),bool)),('FF',ff),('FP',fp)]:
            out[label,k]=v[mask]
        if k in pool.eq:
            flags=[];expected=den=0.
            for a in range(n):
                failures=np.flatnonzero((y==0)&(np.arange(n)!=a)&np.isfinite(mat[a]))
                past=failures[failures<a]
                if len(past):flags.append(float(mat[a,past].max()))
                hits=np.nansum(mat[a,failures])
                expected+=hits/(1+hits)
                den+=len(failures)/(1+len(failures))
            out['earlier',k]=np.array(flags)
            out['permuted',k]=np.array([expected,den])
    return out
