"""Small binary branching decision trees as linear flow constraints."""
import sys
from pathlib import Path
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(OUT.parent/'finite_cert'))
from study import np,scenarios,latent,moments,DESIGNS,failed,rare,mix,w4,pmf
from scipy.optimize import linprog
from math import comb
from itertools import product
keys=('',*DESIGNS['all4'])
def phi(state):
    # pairs are (number of failures, number of successes)
    a=np.zeros(len(keys),dtype=int)
    for js in product(*(range(s+1) for f,s in state)):
        name=''.join(str(j) for j in sorted((f+i for (f,s),i in zip(state,js)),reverse=True) if j)
        v=(-1)**sum(js)
        for (_,s),j in zip(state,js):v*=comb(s,j)
        a[keys.index(name)]+=v
    return a
def law(pop):
    m=moments(pop)
    return np.array([1.]+[m[k] for k in keys[1:]])
pi=np.array([int(k=='11')-int(k=='31') for k in keys])
def units(s):return len(s)+sum(f+p for f,p in s)
def edges(s,cap,L):
    if s:
        yield 'miss',()
        yield 'hit',()
    if sum(map(sum,s))>=L:return
    for i in range(-1,len(s)):
        if i>0 and s[i]==s[i-1]:continue
        if units(s)+1+(i==-1)>cap:continue
        u=list(s)
        if i==-1:u.append((0,0))
        f,p=u.pop(i)
        yield 'new' if i==-1 else str(i),tuple(tuple(sorted(u+[t])) for t in [(f+1,p),(f,p+1)])
class Graph:
    def __init__(self,L=4,cap=8):
        self.L=L
        self.target=np.array([int(k=="11")-int(k==str(L-1)+"1") for k in keys])
        states=[()]
        actions=[]
        for s in states:
            for a,t in edges(s,cap,L):
                for j in t:
                    if j not in states:states.append(j)
                actions.append((s,a,t))
        self.states=states
        self.actions=actions
        self.flow=np.zeros((len(states),len(actions)),dtype=int)
        self.hit=np.zeros((len(keys),len(actions)),dtype=int)
        self.end=np.zeros((2,9,len(keys),len(actions)),dtype=int)
        self.rhs=np.eye(len(states),dtype=int)[0]
        for j,(s,a,t) in enumerate(actions):
            self.flow[states.index(s),j]=1
            for i in t:self.flow[states.index(i),j]-=1
            if not t:
                if a=='hit':self.hit[:,j]=phi(s)
                self.end[int(a=='hit'),units(s),:,j]=phi(s)
    def dist(self,m):return np.einsum('iclj,l->icj',self.end,m)
    def cost(self,m):return .5*np.arange(9)@self.dist(m).sum(0)
    def solve(self,objective,scale=None,verbose=False):
        A=np.vstack([self.flow,self.hit])
        if scale is None:
            A=np.column_stack([A,np.r_[np.zeros(len(self.states)),-self.target]])
            b=np.r_[self.rhs,pi*0]
            objective=np.r_[objective,-1]
        else:b=np.r_[self.rhs,scale*self.target]
        result=linprog(objective,A_eq=A,b_eq=b,method='highs')
        assert result.success,result.message
        if verbose:
            print(result.fun)
            for (s,a,t),x in zip(self.actions,result.x):
                if x>1.e-8: print(s,a,round(x,5))
        return result
