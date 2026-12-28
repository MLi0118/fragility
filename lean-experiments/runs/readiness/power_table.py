"""Illustrative iid planning scenarios, not estimates from the selected pilot."""
from scipy.stats import binom
import csv
rows=[]
for pi in [.005,.008,.01,.011,.012,.015,.018,.02,.025,.03]:
    h=1.5*pi
    uncapped=binom.cdf(16,805,h)
    overflow=min(1.,(1+2.25*pi)**805*(2/3)**81)
    rows.append(dict(pi=pi,hit_rate=h,pass_without_cap=uncapped,
        lower_bound_ideal=max(0,uncapped-overflow),overflow_upper=overflow))
    print(pi,round(uncapped,6),round(max(0,uncapped-overflow),6))
from pathlib import Path
with Path(__file__).with_name('power.csv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)
