"""Exploratory Goedel prompt intervention, paired seeds and identical endpoints."""
import argparse
from collections import Counter
import time

from collect_attempts import pin,signature
from phase4 import BASE,CPU,WEIGHTS,freeze,seed,sha
from phase4_check import Pool,process


class Concise(CPU):
    def __init__(self):
        super().__init__("goedel")
        self.model = "concise"

    def prompt(self,statement,prefix=""):
        return super().prompt(statement,prefix).replace(
            "Start with a short plan as a Lean comment and use intermediate have claims.",
            "Keep the plan under ten words. Use concise tactics and no further comments.")

    def request(self,r,arm,prior=None):
        meta,ids,path = super().request(r,arm,prior)
        meta["seed"] = seed("goedel",r["problem_id"],arm)
        return meta,ids,path


def main():
    p = argparse.ArgumentParser()
    p.add_argument("stage",choices=["run","check","audit"])
    args = p.parse_args()
    rows = freeze()
    pin(BASE/"concise"/"contrast.json",dict(code=signature("phase4_concise.py","phase4_check.py"),
        hypothesis="Shorter output reduces the advantage of continuation over two restarts at 256+256.",
        design="Secondary after seeing primary. Same theorem pairs, Q8 Goedel, seeds, cap, prefill marker and verification. Only instruction changes. Compare length, live share, incremental win and restart recovery. Other checkpoints descriptive."))
    cpu = Concise()
    jobs = [(r,cpu.request(r,a)) for r in rows for a in ("a","b")]
    if args.stage=="run":
        if sha(cpu.weights)!=WEIGHTS:
            raise ValueError("Wrong checkpoint")
        cpu.generate([j for r,j in jobs],"initial")
    else:
        counts = Counter()
        audit = args.stage=="audit"
        if audit:
            jobs.reverse()
        with Pool() as pool:
            for i,(r,j) in enumerate(jobs,1):
                while not j[2].exists() and not audit:
                    time.sleep(10)
                counts.update(process(pool,cpu,r,j,audit))
                print(i,dict(counts),flush=True)
        pin(BASE/"concise"/"initial_checks.json",dict(counts))
        if audit:
            pin(BASE/"concise"/"initial_audit.json",dict(n=len(jobs),matched=counts["solved"]))


if __name__=="__main__":
    main()
