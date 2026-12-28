"""Exact checks of constructed probability laws. No generation or external data."""
from fractions import Fraction as F
from math import comb, log

from sparse_moment_bounds import DESIGNS, upper_bound


def law(q, weights):
    assert sum(weights.values()) == 1
    raw = {x:q*w/x for x,w in weights.items()}
    raw[0] = 1 - sum(raw.values())
    assert min(raw.values()) >= 0
    mu = [sum(w*x**j for x,w in raw.items()) for j in range(5)]
    assert mu[1] == q
    gain = sum(w*x*max(0,q-x*x) for x,w in raw.items())
    moments = {}
    for key in DESIGNS["all4"]:
        val = F(1)
        for digit in key:
            val *= mu[int(digit)]
        moments[key] = val
    return moments, gain, raw


def projection(model, design):
    return {key:model[0][key] for key in DESIGNS[design]}


def counts(weights, n):
    return [sum(w*comb(n,j)*x**j*(1-x)**(n-j) for x,w in weights.items())
            for j in range(n+1)]


def kl(p, r):
    return sum(float(x)*log(float(x/y)) for x,y in zip(p,r) if x)


def main():
    q = F(1,2)
    c = law(q,{F(3,4):F(1)})
    d = law(q,{F(1,4):F(1,3),1:F(2,3)})
    assert projection(c,"three") == projection(d,"three")
    assert c[1] == 0 and d[1] == F(7,96)
    q = F(9,16)
    pa = {F(3,4):F(4,5),1:F(1,5)}
    pb = {F(2,3):F(9,25),F(7,8):F(16,25)}
    a,b = law(q,pa),law(q,pb)
    assert a[1] == 0 and b[1] == F(153,6400)
    for design in ("three","staged","four","all3"):
        assert projection(a,design) == projection(b,design)
    assert a[0]["4"] != b[0]["4"]
    assert a[0]["11"]-a[0]["31"] == F(567,5120)
    threshold = kl([.8,.2],[.05,.95])
    print("Necessary N, complete and censored:", threshold/kl(counts(a[2],4),counts(b[2],4)),
          threshold/(float(q)*kl(counts(pa,3),counts(pb,3))))
    q = F(1,4)
    e = law(q,{F(1,2):F(5,9),F(7,8):F(4,9)})
    f = law(q,{F(1,4):F(2,27),F(5,8):F(20,27),1:F(5,27)})
    assert e[0] == f[0] and e[1] == 0 and f[1] == F(1,288)
    for model,design,degree,lower in [
        (c,"three",6,d[1]),(c,"four",8,0),(a,"four",8,b[1]),
        (a,"all3",6,b[1]),(e,"all4",5,f[1])]:
        bound,_,_ = upper_bound(projection(model,design),degree)
        assert bound >= lower
        print(design,degree,"Bernstein upper",float(bound))
    bound,_,_ = upper_bound(projection(c,"four"),24)
    assert 0 <= bound < F(1,50)
    print("Example 1, degree 24 upper",float(bound))
    assert upper_bound({"11":(F(0), F(1,100))},4)[0] <= F(1,100)


if __name__ == "__main__":
    main()
