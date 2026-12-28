"""Exact binomial mass ratios as an independent check on interval arithmetic."""
from protocol import *
from independent import bound
from concurrent.futures import ProcessPoolExecutor
def compute(item):
    tag,arm,name,n,p,price,den,shouldpass=item
    v,j=bound(n,price,p.numerator,p.denominator)
    assert (den*v<=1)==shouldpass,item
    if name=='test':
        stats=read(D/(tag+'-results.json'))[arm]
        assert abs(float(v)-stats['p_upper'])<1e-15
    print(tag,arm,name,n,str(p),price,'argmax',j,'tail',float(v),'pass',shouldpass,flush=True)
def tasks(tags):
    for tag in tags:
        n=verify(tag)['n']
        for arm,scale in [('wide',1),('mid',2)]:
            d=read(D/'freeze.json')[tag][arm];den=d['den']
            if 'cut' in sys.argv:
                if tag=='gm':continue
                for h in [0,1]:yield (tag,arm,'boundary'+str(h),n,F(scale,50),d['cut']+h,den,h==0)
                continue
            r=read(D/(tag+'-results.json'))[arm];t=r['points']
            yield (tag,arm,'test',n,F(scale,50),t,den,r['passed'])
            for typ,a in [('simultaneous',den),('individual',20)]:
                u=F(str(r[typ+'_pp']))*scale/100
                for h in [0,1]:yield (tag,arm,typ+str(h),n,u-F(h*scale,10000),t,a,h==0)
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=4,mp_context=__import__('multiprocessing').get_context('spawn')) as p:
        list(p.map(compute,tasks(SET if 'cut' in sys.argv else sys.argv[1:])))
