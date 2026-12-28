from pathlib import Path
import numpy as np, json,csv,sys
D=Path(__file__).resolve().parent
def unpack(z,n):
    a,x,y,l,r=np.array(z['pts']).T
    x=x*(1-l);y=y*(1-r)+r
    q=x*a+y*(1-a)
    w=np.r_[n*a,n*(1-a)]
    keep=w>0
    return (np.ascontiguousarray(w[keep]/w[keep].sum()),np.r_[x,y][keep],np.r_[q,q][keep])
worlds={}
for name,z in zip(['P','Q','R'],json.loads((D.parent/'audit/pair.json').read_text()).values()):
    worlds[name]=unpack(z,np.array(z['counts'])/1888)
fits=json.loads((D.parent.parent/'oracle/fits.json').read_text())
for name in ['goedel-0','deepseek-0','deepseek-1']:
    z=fits[name]['mle']
    worlds[name]=unpack(z,np.array(z['weights']))
for g in [0.,.005,.01,.015,.018,.02,.022]:
    b=g*64/3
    worlds['tie'+str(g)]=(np.array([.5*(1-b),b,.5*(1-b)]),np.array([0.,.25,.5]),np.full(3,.25))
    r=8*g
    worlds['dense'+str(g)]=(np.array([r,.7*(1-r),.3*(1-r)]),np.array([.5,.7,0.]),np.array([.5,.49,.49]))
worlds['null']=(np.array([.16,.84]),np.array([.5,1.]),np.array([.5,1.]))
def gain(name):
    w,x,q=worlds[name]
    return w@(x*np.maximum(q-x*x,0))
def save(file,rows):
    with (D/file).open('w',newline='') as f:
        t=csv.DictWriter(f,fieldnames=rows[0]);t.writeheader();t.writerows(rows)
