"""Likelihood geometry, not calibrated intervals. Never estimate null coverage from chi square."""
from solver import *
from rigorous import enclosure
from scipy.optimize import brentq
def ratio(c):
    c=np.array(c)
    fits={}
    def run(t):
        if t not in fits:fits[t]=fit(c,t,tol=3e-7)
        return fits[t]
    mle=run(0)
    def score(t):return run(t)['m'][-1]-.02
    if score(0)<0:
        root=brentq(score,0,1,xtol=5e-7)
        test=run(root)
        over=run(root+1.e-4)
    else:test=over=mle
    # Feasible lower witness for the likelihood under G>=.02.
    if over['m'][-1]<.02:over=run(root+.005)
    assert over['m'][-1]>=.02
    def loss_lo(r):
        cap,steps=enclosure(r['dual'],1+r['t']*r['m'][-1],eps=4.e-7)
        r.update(dual_cap=cap,nodes=steps)
        return r['loss']-sum(c)*(cap-1-r['t']*.02)
    lm=loss_lo(mle);ln=loss_lo(test)
    out=dict(n=int(sum(c)),gain_fit=mle['m'][-1],pi_fit=sum(mle['m'][4:6])/1.5,
          loss_mle=mle['loss'],gap_mle=mle['loss']-lm,loss_null=over['loss'],
          lr_low=np.exp(lm-over['loss']),lr_high=min(1,np.exp(mle['loss']-ln)))
    return out,dict(mle=mle,null_dual=test,null_witness=over)
def save(name,rows):
    with (D/name).open('w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
if __name__=='__main__':
    data=[];records={}
    for m in ('goedel','deepseek'):
        obs,cs=tables(m)
        for k,c in enumerate([obs,*cs]):
            out,rec=ratio(c)
            name=m+'-'+str(k)
            delta=' '.join(np.repeat(NAMES,np.array(c)-obs).tolist())
            records[name]=rec
            data.append(dict(label=name,imputed=delta,**out))
            print(name,delta,out,flush=True)
            save('profile.csv',data)
            (D/'fits.json').write_text(json.dumps(records,indent=1))
