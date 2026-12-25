from score import *
def run():
    out=[]
    for m in ['3c','goedel','deepseek','concise']:
        rows=[x for x in csv.DictReader(open('summary_problem.csv')) if x['model']==m]
        def v(k):return np.array([float(x[k]) for x in rows]).reshape(-1,2)
        for p in ['cap','intro','drop']:
            win=v(p)
            def cost(x):return (x+(1-win)*x[:,::-1]).mean()
            out.append(dict(model=m,schedule=p,output=cost(v('cap_n')),checks=cost(1+v('live')*(p!='cap')),
                       verifier_seconds=cost(v('cap_check')+(v(p+'_time') if p!='cap' else 0)),
                       mid_output=v('mid_n').mean(),mid_checks=1,mid_verify=v('mid_check').mean(),
                       **comp(win.max(1),v('mid').mean(1))))
    export('frontier',tests(out))
if __name__=='__main__':run()
