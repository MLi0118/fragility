"""Descriptive follow-up only. Run after analyze.py and review_study.py."""
from analyze import out,evaluate,write
from progress import read
from collections import Counter
import csv
from scipy.stats import beta,binom
from fractions import Fraction as F
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def example():
    # Equal marginal hit-bit laws with two very different oracle gains.
    def marginal(atoms):
        q=sum(w*x for w,x in atoms)
        return sum(w*q*x*(1-x*x) for w,x in atoms),sum(w*x*max(q-x*x,0) for w,x in atoms)
    pi,g=marginal([(F(5,8),F(4,5)),(F(3,8),F(0))])
    pi*=F(34,100)
    pi2,g2=marginal([(F(3,16),F(1,5)),(F(13,16),F(1))])
    assert pi==pi2==F(306,10000) and g==0 and g2==F(30375,1000000)
    print('counterexample',pi,g,g2)

def main():
    example()
    review=read(out/'recount.json')
    stats=[]
    fig,ax=plt.subplots(figsize=(9.6,4.8),layout='constrained')
    ax.set_axisbelow(True)
    ax.grid(axis='y',color='#e0e5ed')
    ax.spines[['top','right','left']].set_visible(False)
    ax.spines['bottom'].set_color('#dce2ee')
    ax.axhline(17,ls='--',lw=1.2,color='#833441')
    ax.text(792,17.45,'17 hits · stop',color='#833441',fontsize=10,ha='right')
    for m,label,color,stage in [('goedel','Goedel','#236c83','primary'),('deepseek','DeepSeek','#a15318','replication')]:
        r=evaluate(m)
        ref=review[stage]
        for k in ('hits','clean','spent_half','result','eligible','unknown','issued','charged','generated','prefill'):
            assert r[k]==ref[k]
        assert r['distinct']==ref['unique_ids']
        assert r['elapsed_s']==ref['elapsed_seconds']
        rows=[z for z in csv.DictReader((out/(m+'-draws.csv')).open()) if int(z['counted'])]
        h=[j for j,z in enumerate(rows,1) if int(z['hit'])]
        assert len(h)==17 and h[-1]==len(rows)==r['ordered']
        n=len(rows)
        excl=[z for z in rows if z['exclusive']=='1']
        q=beta.isf(.05,17,n-17)
        assert abs(binom.cdf(16,n-1,q)-.05)<1.e-10
        u=q/1.5
        stats.append(dict(model=m,stopped=n,upper_pi_secondary=u,upper_G_secondary=u-4*u**3,
              original_censored_exclusive=sum(z['A']=='censored' for z in excl),
              reference_censored_exclusive=sum(z['B']=='censored' for z in excl),
              unique_exclusive=len(set(z['pid'] for z in excl)),
              resource_affected_hits=sum('resource_failure' in z.values() and int(z['hit']) for z in rows),
              coin_hits=sum(z['route']=='ASB' and int(z['hit']) and not int(z['unknown']) for z in rows),
              reference_observed=sum(z['B']!='skipped' for z in rows)))
        ax.step([0]+h,range(18),where='post',lw=2.4,color=color,label=label)
        ax.scatter([n],[17],s=43,color=color,zorder=5)
        ax.text(n,17.6,f'{label}  {n}',ha='center',color=color,fontweight='bold')
        for value,index in enumerate(h,1):
            if int(rows[index-1]['unknown']):
                ax.scatter([index],[value],s=54,marker='D',edgecolor=color,facecolor='white',linewidth=1.8,zorder=4)
    ax.set_xlim(0,805)
    ax.set_ylim(-.35,19)
    ax.set_yticks([0,4,8,12,16])
    ax.set_xticks([0,100,200,300,400,500,600,700,805])
    ax.set_xlabel('Ordered theorem draws (maximum 805)',labelpad=9)
    ax.set_ylabel('Cumulative audit hits',labelpad=8)
    ax.set_title('Both studies stopped at the hit limit',loc='left',fontsize=16,fontweight='bold',color='#1d3447',pad=15)
    ax.text(790,1,'◇   Unresolved verifier call',ha='right',color='#4f5a68',fontsize=10)
    fig.savefig(out/'stopping.svg')
    fig.savefig(out/'stopping.png',dpi=160)
    write('secondary.csv',stats)
    print(stats)
if __name__=='__main__':main()
