"""Plot analytical power without simulating further theorem draws."""
from study import np, cp, transforms, binom, SIZES, OUT
parts=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1050 426" width="1050" height="426"><rect width="100%" height="100%" fill="white"/>']
def label(x,y,t,size=14,color='#303d50',anchor='start',bold=400):
    parts.append(f'<text font-family="DejaVu Sans, sans-serif" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{bold}" x="{x}" y="{y}">{t}</text>')
def line(x,y,x2,y2,color='#dfe4eb',stroke=1):
    parts.append(f'<path d="M{x},{y}L{x2},{y2}" stroke="{color}" stroke-width="{stroke}"/>')
label(24,32,'Chance of certifying a two-point margin',23,bold=700)
label(24,58,'One-sided 95% confidence   /   Four calls at most   /   Exact binomial power',15)
colors=['#87549c','#09765f']
for x,c,t in zip([28,205],colors,['Original staged','Randomized sibling']):
    line(x,84,x+26,84,c,3)
    label(x+34,89,t,14,c)
for i,n in enumerate(SIZES):
    x0=64+i*334
    label(x0+132,125,f'{n:,} theorems',16,anchor='middle',bold=700)
    for y in [0,20,40,60,80,100]:
        ly=338-1.94*y
        line(x0,ly,x0+273,ly,'#93a4b8' if y==80 else '#e2e7ed')
        if i==0 or y==80:label(x0-7,ly+4,str(y)+'%',12,anchor='end')
    for x in range(6):
        xx=x0+273*x/5
        label(xx,360,f'{x*.5:g}%',12,anchor='middle')
    p=np.linspace(0,.025,251)
    for j,u in enumerate((cp(n,.05)[1],transforms(cp(n,.05)[1]/1.5))):
        k=int((u<=.02).sum()-1)
        y=binom.cdf(k,n,p*(1+.5*j))
        pts=' '.join(f'{x0+273*x/.025:.2f},{338-194*v:.2f}' for x,v in zip(p,y))
        parts.append(f'<polyline points="{pts}" stroke="{colors[j]}" stroke-width="3" fill="none"/>')
label(525,390,'Probability that the original and restart fail and at least one suffix succeeds',15,anchor='middle',bold=700)
label(525,414,'This probability counts chance wins as well as useful repair opportunities.',13,anchor='middle')
(OUT/'power.svg').write_text('\n'.join(parts+['</svg>']))
