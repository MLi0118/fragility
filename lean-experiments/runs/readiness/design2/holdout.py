"""Independent random numbers for a few selected simulation plans."""
from experiment import *
from scipy.stats import beta
rows=[]
for i,(name,depth,plansB) in enumerate([('goedel',32,[(14,1650),(17,1850)]),('deepseek',128,[(9,1650),(18,3000),(24,3500)])]):
    opts=[plans(4,4000)[j] for j,_ in plansB]
    for l,e in enumerate([0,.00025,3/2200]):
        reps=20000
        trial=sample(load(name+'-0'),4,opts,seed=89128142+50*i+l,reps=reps,err=e,depth=depth)
        for (n,j),(_,B),v in zip(opts,plansB,trial.transpose(1,0,2)):
            c=(v[:,0]<=B).sum()
            rows.append(dict(name=name,depth=depth,n=n,j=j,B=B,err=e,reps=reps,p=c/reps,
                         lo=beta.ppf(.025,c,reps-c+1),hi=beta.ppf(.975,c+1,reps-c),
                         b80=np.quantile(v[:,0],.8,method='inverted_cdf') if (v[:,0]<=4000).mean()>=.8 else '>4000',
                         size=binom.cdf(j,n,.04)))
save('holdout.csv',rows)
