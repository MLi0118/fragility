from score import *
def main():
    z=load(['exit','replica','reclaim','concise'],lambda r:r.get('t',1))
    rows=[];pol=[]
    for model in ['3c','goedel','deepseek','concise']:
        data=read(R/('phase3c' if model=='3c' else 'phase4')/'protocol.json')['rows']
        for r in data:
            for i in range(2):
                a=base(model,r['problem_id'],i)
                k=z.get((model,r['problem_id'],i),{})
                assert a['live']==bool(k)
                q=dict(model=model,pid=r['problem_id'],split=r['split'],i=i,**a)
                for arm in ('intro','drop'):
                    q[arm]=max(a['cap'],k[arm] if k else 0)
                    q[arm+'_long']=max(q[arm],a['full'])
                    q[arm+'_out']=a['cap_n'] if q[arm] else a['full_n']
                    q[arm+'_time']=k.get(arm+'_s',0)
                rows.append(q)
        for split in ['overall','workbook','valid']:
            sub=[r for r in rows if r['model']==model and (split=='overall' or r['split']==split)]
            if not sub:continue
            def v(key):return np.array([r[key] for r in sub])
            for level in ['attempts','theorems']:
                def unit(key):
                    values=v(key).reshape(-1,2)
                    if level=='attempts':return values.mean(1)
                    else:return values.max(1)
                for a,b in [('drop','intro'),('drop','cap'),('drop','mid'),('drop_long','full'),('drop_long','intro_long')]:
                    out=dict(model=model,split=split,level=level,policy=a,ref=b,**comp(unit(a),unit(b)))
                    out['count']=int(out['wins']*(2 if level=='attempts' else 1))
                    out['ref_count']=int(out['ref_wins']*(2 if level=='attempts' else 1))
                    if level=='attempts':
                        out.update(drop_s=float(v('drop_time').sum()),intro_s=float(v('intro_time').sum()),
                           saving_pct=100*(1-v('drop_out').sum()/v('full_n').sum()),
                           attempts=len(sub),early_eligible=int(v('live').sum()))
                    pol.append(out)
    export('summary_problem',rows);export('summary',tests(pol))
if __name__=='__main__':main()
