"""Descriptive exchangeability and verifier checks. Never affect the confirmation decision."""
from data import *
from collections import defaultdict,Counter
import sys
sys.path.append(str(D.parent/'deep_replay'))
from analyze import permute
from compare import dynamic
def run(tag):
    ds=records(tag)
    out=defaultdict(dict)
    for f in sorted((D/tag).glob('raw-*.json')):
        b=read(f)
        if b['stage'] not in ('first','rest'):continue
        for c in b['cases']:out[c['index']][c['t']]=c
    y=[];slots=[];p=[];matches=0;equal=0;seeds=[]
    for i,tab in sorted(out.items()):
        arr=[];inds=[]
        assert len(tab)==16 and flag(ds[i],'all')==1
        for t in range(16):
            c=tab[t];z=[c['streams'][a][0] for a in 'BST']
            s,u=z[1:]
            assert s['top20']==u['top20']
            a=np.array(s['top20'][1])
            prob=np.exp((a-a.max())/.7)
            prob=prob[:np.searchsorted(prob.cumsum(),.95*prob.sum())+1]
            prob/=prob.sum();p.append(prob@prob)
            matches+=s['tokens'][0]==u['tokens'][0]
            equal+=s['tokens']==u['tokens']
            inds.append([v['slot'] for v in z])
            arr.append(ds[i]['tape'][t])
            seeds.append([np.random.Generator(np.random.PCG64(v['seed'])).random(64) for v in z])
        slots.append(inds);y.append(arr)
    p=np.array(p)
    print(tag,'same first token pairs',matches,'of',len(p),'expected',p.sum(),'sd',np.sqrt(p@(1-p)),'identical strings',equal)
    print('64 uniforms per stream, correlation',np.corrcoef(np.array(seeds).transpose(1,0,2).reshape(3,-1)))
    y=np.array(y)
    print('fresh & ending rates',np.mean(y==0,axis=(0,1)),'unknown',np.sum(y<0,axis=(0,1)))
    rows=permute(y,np.array(slots),517731 if tag=='dev' else 817731)
    save(tag+'-permutation.csv',rows)
    print('randomization checks',[(z['test'],z['p']) for z in rows])
    n=len(ds)
    print('all screen roles fail',np.sum(np.array([d['ends'] for d in ds])==1,axis=0))
    print('distinct',len({d['pid'] for d in ds}),'shares ID with dev',len(set(d['pid'] for d in ds)&set(r['pid'] for r in records('dev'))))
    for mode in ('all','thin','adaptive'):
        f=[dynamic(d)[0] if mode=='adaptive' else flag(d,mode) for d in ds]
        hit=[d for d,k in zip(ds,f) if k==1]
        print(mode,'hits',len(hit),'unknown',f.count(-1),'cleared by 4/8/12/16/32',[sum((path(d,t) or 0)>0 for d in hit) for t in (4,8,12,16,32)])
        for t in (4,8,12,16,32):
            paid=sum(dynamic(d)[1] for d in ds)/2 if mode=='adaptive' else n*2.5+sum(d['k'] in [1,2,3] for d in ds)
            for d in hit:
                for j in range(t):
                    b,s,u=d['tape'][j]
                    paid+=1.5+.5*int(s!=0)
                    if path(d,j+1):break
            r=sum((path(d,t) or 0)<=0 for d in hit)+f.count(-1)
            print('  depth',t,'retained',r,'charge to stop on clear',paid,'binomial tail' if mode!='all' else 'unthinned',binom.cdf(r,n,.04) if mode!='all' else '')
if __name__=='__main__':run(sys.argv[1])
