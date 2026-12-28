"""Observed trajectories, 16 comparisons per flag. Plot only the common horizon."""
import numpy as np
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from pathlib import Path
D=Path(__file__).resolve().parent
fig,axes=plt.subplots(1,2,figsize=(12.6,7.8))
ink='#152837';muted='#516676';up='#097772';down='#bb551f';tie='#e4ebed'
fig.subplots_adjust(left=.045,right=.963,top=.77,bottom=.18,wspace=.1)
fig.text(.042,.924,'Deep replay on previously flagged proof prefixes',fontsize=21,color=ink,weight='bold')
fig.text(.043,.872,'One fresh attempt versus two endings at token 128. Each row starts at lead one. A ring marks the first return to zero.',fontsize=11,color=muted)
for ax,m in zip(axes,['goedel','deepseek']):
    rows=list(csv.DictReader(open(D/f'{m}-flags.csv')))
    a=list(csv.DictReader(open(D/f'{m}-limit-impact.csv')))
    rows.sort(key=lambda r: (int(r['cleared'] or 999),int(r['index'])))
    ax.set_xlim(-3,22)
    ax.set_ylim(16.1,-1.4)
    ax.axis('off')
    ax.set_title(('Goedel' if m=='goedel' else 'DeepSeek')+'    '+str(sum(int(r['cleared'] or 999)<=16 for r in rows))+' of '+str(len(rows))+' cleared',loc='left',fontsize=14,color=ink,weight='bold',pad=7)
    for i in range(16):
        ax.text(i,-.94,str(i+1),ha='center',va='center',size=8,color=muted)
    ax.text(-1.4,-.94,'Draw',ha='right',size=9,color=muted,va='center')
    ax.text(19,-.94,'Solves / 16',ha='center',size=9,color=muted,va='center')
    for j,row in enumerate(rows):
        ax.text(-1.4,j,row['index'],ha='right',va='center',fontsize=9,color=ink)
        for i,step in enumerate(row['trajectory'][:16]):
            ax.add_patch(Rectangle((i-.45,j-.44),.9,.88,color={'+':up,'-':down,'.':tie,'?':'#cb9bd0'}[step],linewidth=0))
            if int(row['cleared'] or 999)==i+1:
                ax.scatter(i,j,s=62,facecolors='none',edgecolors='white',linewidth=1.65)
        r=next(x for x in a if x['index']==row['index'])
        ax.text(18,j,str(row['fresh_successes']),ha='center',va='center',color=down,weight='bold',fontsize=10)
        ax.text(20,j,str(16-int(r['both_fail'])),ha='center',va='center',color=up,weight='bold',fontsize=10)
for x,c,s in [(.043,up,'Only endings solve  (+1)'),(.32,down,'Only fresh solves  (−1)'),(.58,tie,'Both or neither solve  (0)')]:
    fig.add_artist(Rectangle((x,.129),.014,.022,transform=fig.transFigure,facecolor=c))
    fig.text(x+.02,.13,s,color=ink,fontsize=10)
fig.text(.043,.081,'Right columns give fresh (orange) and ending-pair (teal) solves across all 16 comparisons, including after clearance.',color=muted,fontsize=10)
fig.text(.043,.047,'Draw numbers refer to the original model-specific ledger. Selected flags are unrepresentative of the full workload.',color=muted,fontsize=10)
for ext in ['pdf','png']:fig.savefig(D/f'paths.{ext}',dpi=156)
