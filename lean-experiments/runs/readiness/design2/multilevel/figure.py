"""Prepare the main results table and draw pointwise Monte Carlo intervals."""
import csv, json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import PercentFormatter

names={'deepseek-0':'DeepSeek fit','P':'Goedel P','Q':'Goedel Q','R':'Goedel R','tie0.01':'Tie stress'}
rows=[]
data={(r['name'],int(r['B'])):r for i in range(3) for r in csv.DictReader(open(f'control{i}.csv'))}
for i in range(10):
    d=json.load(open(f'plan{i}.json'))
    r=data[d['name'],d['B']]
    signed,anti=json.load(open(f'signed{i}.json'))
    gap,se=float(r['gap']),float(r['se'])
    rows.append(dict(plan=i,**r,lo95=gap-1.96*se,hi95=gap+1.96*se,signed=signed['pass_rate'],anti=anti['pass_rate']))
rows.sort(key=lambda r:(list(names).index(r['name']),int(r['B'])))
with open('comparison.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0])
    w.writeheader()
    w.writerows(rows)
fig,(a,b)=plt.subplots(1,2,figsize=(11,5.6),gridspec_kw={'width_ratios':[1.22,1]})
fig.subplots_adjust(left=.219,right=.972,top=.78,bottom=.19,wspace=.11)
ink='#182e43'
blue='#006f75'
grey='#697991'
for ax in (a,b):
    ax.set_axisbelow(True)
    ax.grid(axis='x',color='#d9e1e8',lw=.65)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0,pad=7,colors=ink)
    ax.set_ylim(9.55,-.55)
    for i in [1.5,2.5,4.5,7.5]:
        ax.axhline(i,color='#d9e1e8',lw=.7)
a.set_xlim(0,90)
a.set_xticks(range(0,91,15))
a.xaxis.set_major_formatter(PercentFormatter(100))
a.set_yticks(range(10),[f"{names[r['name']]}     {int(r['B']):,}" for r in rows])
b.set_yticks([])
b.set_xlim(-1.25,3.25)
b.axvline(0,color=ink,lw=1)
for key,c,m,label in [('signed','#bb7336','^','Independent levels'),('count',grey,'o','Replay counting'),('multi',blue,'D','Selective audit')]:
    a.scatter([100*float(r[key]) for r in rows],np.arange(10)+dict(signed=0,count=-.115,multi=.115)[key],color=c,s=31,marker=m,label=label)
b.errorbar([100*float(r['gap']) for r in rows],range(10),xerr=[196*float(r['se']) for r in rows],fmt='o',ms=5,color=blue,capsize=3)
fig.text(.04,.92,'Selective follow-up gives small gains over tuned replay counting',weight='bold',size=17,color=ink)
fig.text(.04,.855,'Simulated probability of certifying an oracle gain below two points   /   Complete verifier outcomes',size=11,color=grey)
a.set_title('Power at the stated budget',loc='left',weight='bold',color=ink,size=11)
b.set_title('Selective audit minus counting  (pp)',loc='left',weight='bold',color=ink,size=11)
a.legend(ncol=3,loc='upper left',bbox_to_anchor=(-.5,-.105),frameon=False,fontsize=10,columnspacing=1)
fig.text(.612,.08,'Bars show pointwise 95% Monte Carlo intervals.',color=grey,size=9.5)
fig.text(.04,.03,'Budgets are full-generation equivalents. Each method is tuned separately for each synthetic workload and budget.',color=grey,size=9.5)
fig.savefig('power.png',dpi=155)
fig.savefig('power.pdf')
