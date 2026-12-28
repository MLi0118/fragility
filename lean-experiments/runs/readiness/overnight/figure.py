import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import csv
from pathlib import Path
D=Path(__file__).resolve().parent
def load(name):return list(csv.DictReader((D/name).open()))
r=load('requirements.csv')
rows=load('test-comparison.csv')
p=load('paired.csv')
g=load('gatecheck.csv')
n=722
ref=[z for z in rows if int(z['n'])==n]
def rate(k):return float(next(z['rate'] for z in ref if z['method']==k))
def paired(k):return float(next(z['power'] for z in p if z['tag']=='test' and int(z['n'])==n and z['baseline']==k))
avg=float(next(z['count32'] for z in g if z['tag']=='test' and int(z['n'])==n))
plt.rcParams.update({'font.size':10,'text.color':'#172a3f','axes.labelcolor':'#29415a','xtick.color':'#29415a','ytick.color':'#29415a','axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':'#ced8e2'})
fig,(ax,bx)=plt.subplots(1,2,figsize=(11.5,4.3),gridspec_kw={'width_ratios':[1.2,1]})
fig.subplots_adjust(left=.065,right=.965,bottom=.17,top=.81,wspace=.52)
ax.set_title('A   Guaranteed power by assumed score',loc='left',fontweight='bold',fontsize=12,pad=28)
ax.text(0,1.055,'Mixed screens ≤12%   ·   Triggers ≤5%   ·   Overflow ≤1%',transform=ax.transAxes,fontsize=9)
ax.set_axisbelow(True);ax.grid(axis='y',color='#e3e9ef')
for col,x in zip(['#007f71','#3c67a5','#c46426'],[1.0,1.25,1.5]):
    ax.plot([int(v['n']) for v in r],[float(v['floor_at_'+str(x)]) for v in r],color=col,lw=2,marker='o',ms=4,label=f'{x:.2f} pp')
ax.set_ylim(.15,1.01);ax.set_xlim(430,2910);ax.set_xticks([480,960,1440,1920,2400,2880]);ax.yaxis.set_major_formatter(PercentFormatter(1))
ax.set_xlabel('Draws at the corresponding budget',labelpad=8)
ax.legend(loc='lower right',title='Mean score / 2',frameon=False,fontsize=9,title_fontsize=9)
bx.set_title('B   Projected power on fresh data',loc='left',fontweight='bold',fontsize=12,pad=28)
bx.text(0,1.055,'722 draws   ·   3,000 output equivalents   ·   Exploratory',transform=bx.transAxes,fontsize=9)
bx.set_axisbelow(True);bx.grid(axis='x',color='#e3e9ef')
vals=[('Counting, 32',rate('count32'),avg),('Fitted, 8',rate('fitted8'),None),('Closed form, 8',rate('closed8'),None),('Ordered, 8',rate('ordered8'),rate('averaged8'))]
for j,(label,value,alt) in enumerate(vals):
    if alt:
        bx.plot([value,alt],[j,j],color='#9eacb9',lw=2,zorder=1)
        bx.scatter(alt,j,s=55,facecolor='white',edgecolor='#c46426',lw=2,zorder=3,label='Averaged' if not j else None)
    bx.scatter(value,j,s=64,color='#007f71',zorder=3,label='Recorded order' if not j else None)
    bx.text(value+.012,j,f'{100*value:.1f}%',va='center',fontsize=9)
bx.set_xlim(.70,1.015);bx.set_ylim(4.28,-.5)
bx.set_yticks(range(len(vals)),[v[0] for v in vals]);bx.tick_params(axis='y',length=0)
bx.set_xticks([.7,.8,.9,1]);bx.xaxis.set_major_formatter(PercentFormatter(1))
bx.legend(frameon=False,fontsize=9,ncol=2,loc='lower left',handletextpad=.4,columnspacing=1.1)
bx.set_xlabel('Chance of certifying the two-point margin',labelpad=8)
fig.savefig(D/'power.png',dpi=155)
fig.savefig(D/'power.pdf')
