import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
D=Path(__file__).resolve().parent
ink='#152837';muted='#526777';up='#08766e';down='#b84f19';tie='#dfe7ed'
fig,axes=plt.subplots(2,1,figsize=(10.3,10.6))
fig.subplots_adjust(top=.845,bottom=.128,left=.05,right=.965,hspace=.31)
fig.text(.048,.947,'When did the replay flags clear?',fontsize=21,color=ink,weight='bold')
fig.text(.05,.905,'Each row tracks one saved prefix. The walk starts at one and stops at zero. A ring marks clearance.',fontsize=11,color=muted)
for ax,m in zip(axes,['goedel','deepseek']):
    rows=list(csv.DictReader(open(D/f'{m}-through32.csv')))
    rows.sort(key=lambda r:(int(r['first_clear'] or 99),int(r['lead_if_active_32'] or 0)))
    ax.axis('off')
    ax.set_xlim(-2.3,35);ax.set_ylim(15.8,-1.9)
    ax.set_title(('Goedel' if m=='goedel' else 'DeepSeek')+'     '+str(sum(bool(r['first_clear']) for r in rows))+' of '+str(len(rows))+' cleared by step 32',loc='left',fontsize=13,weight='bold',color=ink,pad=4)
    for j in (1,4,8,12,16,20,24,28,32):
        ax.text(j-1,-1.12,str(j),ha='center',va='center',fontsize=9,color=muted)
    ax.text(-1.1,-1.12,'Draw',ha='right',va='center',fontsize=9,color=muted)
    ax.text(33.4,-1.12,'Final lead',ha='center',va='center',fontsize=9,color=muted)
    ax.axvline(15.5,0,.91,c='#506779',lw=.85)
    for j,r in enumerate(rows):
        ax.text(-1.1,j,r['index'],ha='right',va='center',fontsize=9,color=ink)
        ax.text(33.4,j,r['lead_if_active_32'] or '0',ha='center',va='center',fontsize=9,color=ink)
        for i,a in enumerate(r['path'][:int(r['first_clear'] or 32)]):
            ax.add_patch(Rectangle((i-.46,j-.43),.92,.86,linewidth=0,facecolor={'+':up,'-':down,'.':tie}[a]))
            if i+1==int(r['first_clear'] or 0):ax.scatter(i,j,s=45,facecolors='none',edgecolors='white',linewidth=1.4)
for x,c,s in [(.05,up,'Only endings solve  (+1)'),(.375,down,'Only fresh solves  (−1)'),(.68,tie,'Both or neither solve  (0)')]:
    fig.add_artist(Rectangle((x,.081),.016,.016,transform=fig.transFigure,facecolor=c))
    fig.text(x+.023,.082,s,color=ink,fontsize=9.6)
fig.text(.05,.043,'The line marks step 16. White space omits post-clearance outcomes. Draw IDs refer to earlier model-specific screens.',color=muted,fontsize=9.5)
for ext in ('pdf','png'):fig.savefig(D/f'clearance.{ext}',dpi=132)
