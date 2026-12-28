import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from pathlib import Path
import csv,json
D=Path(__file__).resolve().parent
data=lambda tag:json.loads((D/(tag+'-results.json')).read_text())
plt.rcParams.update({'font.size':11,'text.color':'#233447','axes.labelcolor':'#35485c','xtick.color':'#35485c','ytick.color':'#35485c','axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False})
fig=plt.figure(figsize=(12,6.1),facecolor='white')
teal='#00756D';blue='#365C9B';ink='#193047'
fig.text(.04,.918,'How much can the oracle gain over restart?',weight='bold',size=21,color=ink)
fig.text(.04,.858,'Absolute success gain across all initial attempts, in percentage points',size=12)
a=fig.add_axes([.202,.20,.343,.465]);b=fig.add_axes([.681,.20,.282,.465])
fig.text(.04,.755,'First study',size=14,weight='bold')
fig.text(.60,.755,'Independent follow-up',size=14,weight='bold')
fig.text(.60,.695,'DeepSeek on miniF2F  ·  expanded oracle',size=11)
for ax,hi in [(a,4.16),(b,2.7)]:
    ax.set_xlim(0,hi);ax.set_ylim(-.55,3.55)
    ax.tick_params(length=0,pad=7)
    ax.grid(axis='x',color='#e2e8ef')
    ax.axvline(2,color='#AB5526',lw=1.35,dashes=(4,3))
    ax.set_axisbelow(True)
a.set_xticks(range(5));b.set_xticks([0,.5,1,1.5,2,2.5])
a.set_yticks(range(4),['Goedel  /  Workbook','Goedel  /  miniF2F','DeepSeek  /  Workbook','DeepSeek  /  miniF2F'])
for i,tag in enumerate(['gw','gm','dw','dm']):
    for arm,offset,col in [('mid',.165,teal),('wide',-.165,blue)]:
        y=i+offset;x=data(tag)[arm]['simultaneous_pp']
        a.plot([0,x],[y,y],lw=3,color=col,alpha=.34);a.scatter(x,y,color=col,s=58,zorder=4)
        a.text(x+.10,y,f'{x:.2f}',bbox=dict(boxstyle='square,pad=0.05',fc='white',ec='none'),ha='left',va='center',weight='bold',color=col,size=10)
fig.legend(handles=[Line2D([],[],marker='o',color=c,linestyle='',label=l) for c,l in [(teal,'Midpoint'),(blue,'Expanded')]],frameon=False,loc='center',bbox_to_anchor=(.323,.765),ncol=2,columnspacing=.85,handletextpad=.25)
b.set_yticks([2.43,.83],['8 replays','16 replays'])
sd=data('sd')
for ypos,t in [(2.43,'8'),(.83,'16')]:
    x=sd[t]['upper_pp'];lo=sd['lower']['lower_pp']
    b.plot([lo,x],[ypos,ypos],lw=4,color=blue,solid_capstyle='round')
    b.scatter([lo,x],[ypos]*2,s=70,color=blue)
    b.text((lo+x)/2,ypos+.33,f'{lo:.2f}  –  {x:.2f}',ha='center',color=blue,weight='bold')
fig.text(.04,.07,'Each study has separate 95% simultaneous coverage. The first shows upper limits. The follow-up shares one lower limit.',size=10.5)
fig.text(.04,.03,'Dashed lines mark the two-point margin. Replays measure the oracle and are unavailable to the retry policy.',size=10.5)
fig.savefig(D/'bounds.png',dpi=160)
