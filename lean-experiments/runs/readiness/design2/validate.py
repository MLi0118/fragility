from experiment import *
from scipy.stats import beta
def validate(name):
    idx=int(name=='deepseek')
    B=[1650,3000][idx]
    k,L=[(4,32),(2,96)][idx]
    opts=plans(4,4000)
    z=load(name+'-0')
    jstar=[14,18][idx]
    subset=[opts[j] for j in ([12,13,14,15,16] if not idx else [8,9,10,14,15,16,17,18,19,20,21])]
    d=dist(z,4,k,L)
    rows=[]
    for (n,j),v in zip(subset,sample(z,4,subset,reps=20000,seed=120024+idx,K=k,L=L).transpose(1,0,2)):
        counts=(v[:,0]<=B).sum()
        p=power(d,n,j,B)
        r=dict(n=n,j=j,B=B,pass_rate=counts/len(v),lo=beta.ppf(.025,counts,len(v)-counts+1),hi=beta.ppf(.975,counts+1,len(v)-counts),
            queue80=np.quantile(v[:,0],.8,method='inverted_cdf'),at1650=np.mean(v[:,0]<=1650),optimistic=np.mean(v[:,1]<=B),
            serial=np.mean(v[:,2]<=B),serial_calc=p,ceiling=binom.cdf(j,n,2*base(z)[0]),size=binom.cdf(j,n,.04))
        assert abs(r['serial']-p)<.019
        rows.append(r)
    save('repeat-'+name+'.csv',rows)
    rows=[]
    def stress(label,kind='mle',e=0.,depth=100000,reps=3000):
        zz=load(label,kind)
        y=sample(zz,4,[opts[jstar]],reps=reps,seed=2070511+len(rows)+100*idx,err=e,depth=depth)[:,0,0]
        rows.append(dict(world=label,fit=kind,G=base(zz)[0],pi=base(zz)[1],err=e,depth=depth,reps=reps,B=B,p=np.mean(y<=B),p4000=np.mean(y<=4000)))
    for tag in fits:
        if tag.startswith(name):
            stress(tag)
            if not tag.endswith('-0'):
                stress(tag,'low',reps=1000)
                stress(tag,'high',reps=1000)
    for depth in (8,16,32,64,128,256):
        stress(name+'-0',depth=depth,reps=5000)
    for e in (.00025,.0005,.001,3/2200,.002):
        stress(name+'-0',e=e,reps=5000)
    save('stress-'+name+'.csv',rows)
if __name__=='__main__':
    import sys
    validate(sys.argv[1])
