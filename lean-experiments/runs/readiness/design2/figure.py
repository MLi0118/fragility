from pathlib import Path
import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=Path(__file__).resolve().parent
def read(file):
    with (D/file).open() as f:return list(csv.DictReader(f))
fig,ax=plt.subplots(1,2,figsize=(10.2,4.35),sharey=True)
fig.subplots_adjust(left=.079,right=.968,top=.79,bottom=.24,wspace=.11)
fig.suptitle('How often would a new study certify the two-point margin?',x=.053,y=.975,ha='left',weight='bold',size=15,color='#12263d')
fig.text(.054,.864,'Fixed plans on the central fitted workloads  •  20,000 simulations per point  •  one-sided 5% tests',size=10,color='#48637a')
for a,name,i in zip(ax,['goedel','deepseek'],[0,1]):
    a.set_title(['Goedel','DeepSeek'][i],loc='left',size=12,weight='bold',pad=4)
    a.spines[['top','right','left']].set_visible(False)
    a.spines['bottom'].set_color('#b6c2cf')
    a.tick_params(length=0,pad=5,labelcolor='#274661')
    a.set_axisbelow(True)
    a.grid(axis='y',color='#e6ebf0',lw=.85)
    a.axhline(80,ls='--',color='#52697c',lw=1)
    a.set_ylim(0,101)
    a.set_yticks(range(0,101,20),[str(x)+'%' for x in range(0,101,20)])
    a.set_xlim(-.52,1.52)
    rr=[r for r in read('holdout.csv') if r['name']==name and int(r['n'])!=390]
    for z,(e,label,color) in enumerate([(0,'No unresolved verdicts','#08796f'),(.00025,'0.025% unresolved','#5276b8'),(3/2200,'0.136% unresolved','#c96737')]):
        v=[float(r['p'])*100 for r in rr if float(r['err'])==e]
        xx=np.arange(2)+(z-1)*.255
        b=a.bar(xx,v,width=.235,color=color,label=label)
        a.bar_label(b,fmt='%.1f',padding=2,color='#203851',fontsize=9)
    a.set_xticks([0,1],[f"{int(r['B']):,} units\n{r['n']} draws" for r in rr if float(r['err'])==0],size=9)
fig.legend(*ax[0].get_legend_handles_labels(),loc='lower center',ncol=3,frameon=False,fontsize=10,bbox_to_anchor=(.5,.029))
fig.savefig(D/'planning.png',dpi=155)
