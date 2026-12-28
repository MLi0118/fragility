"""Follow-up on boundary, transfer and missingness with stronger randomized control."""
from control import *
from independent import check
def study():
    data={(r['name'],int(r['B'])):int(r['n_count']) for j in range(3) for r in csv.DictReader(open(f'control{j}.csv'))}
    rows=[]
    for label in ['0','4','_joint1650','_joint3000']:
        d=json.loads(Path(f'plan{label}.json').read_text())
        B=d['B']
        names=['P','Q','R'] if label.startswith('_') else [d['name']]
        if label=='4':names+=['null','tie0.02','deepseek-1']
        for name in names:
            n=data.get((name,B),data['deepseek-0',3000] if label=='4' else d['n0'])
            for err in ([0.] if name in ('null','tie0.02','deepseek-1') or label.startswith('_') else [0.,.00025,3/2200]):
                seed=85065231+len(rows)*9
                reps=60000 if name=='null' else 30000
                a=trials(name,d['n'],B,d['K'],d['L'],seed,reps,err)
                safe=evaluate(a,B,d['rule'])
                a[:,1]=0
                iid=evaluate(a,B,d['rule'])
                b=trials(name,n,B,1,0,seed+1,reps,err,cs=only)
                j=int(binom.ppf(.05,n,.04))
                f=(.05-binom.cdf(j-1,n,.04))/binom.pmf(j,n,.04)
                t=b[:,0]-b[:,-1]
                count=(b[:,2]<=2*B)*((t<j)+f*(t==j))
                rows.append(dict(plan=label,name=name,B=B,n_count=n,err=err,reps=reps,safe=safe.mean(),iid=iid.mean(),count=count.mean(),se=np.sqrt((safe.var()+count.var())/reps)))
                print(rows[-1],flush=True)
    save('stress.csv',rows)
if __name__=='__main__':
    d=json.loads(Path('plan8.json').read_text())
    print('Independent recheck for Q at 3000',np.mean([check(d,8892363+j) for j in range(10)]),flush=True)
    study()
