from independent import *
from scipy.stats import binom
def tail(n,k,p):
    return sum(comb(n,i)*p**i*(1-p)**(n-i) for i in range(k+1))
# Every step has exact conditional marginal. Steps within each walk dependent.
seq=[[1]*5]*3+[[0 if t!=j else -1 for t in range(5)] for j in range(5)]
for col in zip(*seq):
    assert (col.count(1),col.count(-1),col.count(0))==(3,1,4)
# 303 out of 1888 sites at x=q=.5, others x=q=1.
fraction=F(303,1888)
assert fraction/8>F(1,50)
flag=fraction*F(3,8)
h=fraction*F(3,8)*F(3,8)
print("Actual gain",float(fraction/8))
print('Correlated steps, cap at 5 rounds, unlimited B',float(tail(544,14,h)))
# Simulated x=1 always costs 2.5. Count x=.5 <=110 and flags <=40.
# Each gate with x=.5 costs at most 3.5. Positive walks only get one
# step while a returning flag remains. Thus 90 replay steps suffice if
# #positive <=14 and the sum of first return times plus #positive <=90.
def pmf(n,k,p):
    return comb(n,k)*p**k*(1-p)**(n-k)
# Successful ordered strings on f flags with j positive walks and cost <=90 steps
dp={(0,0):1}
lo=F(0)
for f in range(41):
    chances=F(sum(dp.values()),8**f)
    lo+=pmf(544,f,flag)*tail(544-f,110-f,(fraction-flag)/(1-flag))*chances
    dd={}
    for (j,t),w in dp.items():
        for a,b in [(1,1)]*3+[(0,u) for u in range(1,6)]:
            key=j+a,t+b
            if key[0]<=14 and key[1]<=90:dd[key]=dd.get(key,0)+w
    dp=dd
assert lo>F(1,20)
print('Exact lower on false pass at B=1650, L=32 under correlated replays',float(lo))
# Exact two-look union for G=.02 (permanent indicators)
p=F(1,25)
both=sum(comb(390,i)*p**i*(1-p)**(390-i)*tail(154,14-i,p) for i in range(10))
print('Uncorrected two-look union at infinite depth',float(tail(390,9,p)+tail(544,14,p)-both))
