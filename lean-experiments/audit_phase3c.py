"""Fresh verification of all accepted endpoints and independent baseline recount."""
import argparse
from collections import Counter
import time

from collect_attempts import save, pin, signature
from hierarchy import read
from phase3c_gpu import BASE, CUTS, MAX, Decoder
from phase3c_verify import load_streams, protocol, run_check, stops, verified, path_for
from verifier import Pool


def audit(watch):
    decoder = Decoder()
    rows = protocol()
    pin(BASE/"audit_code.json",signature("audit_phase3c.py"))
    counts = Counter()
    baseline = {str(t):Counter() for t in CUTS}
    all_files = set()
    with Pool() as pool:
        for n,row in enumerate(rows,1):
            pid = row["problem_id"]
            while watch and not (BASE/"raw"/(pid+".json")).exists():
                time.sleep(15)
            pair,source = load_streams(decoder,row)
            endpoints = list(stops(pair))
            while watch and not all(path_for(pid,i,end).exists() for i,end in endpoints):
                time.sleep(10)
            status = {}
            for i,end in reversed(endpoints):
                path = path_for(pid,i,end)
                all_files.add(path)
                old = verified(pid,i,end,source)
                status[i,end] = old["status"]=="solved"
                counts[old["status"]]+=1
                if not status[i,end]:
                    continue
                target = BASE/"rechecked"/pid/path.name
                if not target.exists():
                    again = run_check(pool,decoder,row,pair["draws"][i],end)
                    save(target,dict(again,pid=pid,arm=i,end=end,source=source))
                new = read(target)
                if (any(new[k]!=old[k] for k in ("source","pid","arm","end","status","body","raw_sha"))
                    or new["verification"]["audit"]!=old["verification"]["audit"]):
                    raise ValueError("Revalidation disagreement "+str(target))
            def success(i,cap):
                return status[i,min(cap,len(pair["draws"][i]["tokens"]))]
            for t in CUTS:
                for i in (0,1):
                    baseline[str(t)]["long"]+=success(i,MAX)
                    baseline[str(t)]["two"]+=success(i,t) or success(1-i,MAX-t)
            print(n,pid,counts["solved"],flush=True)
    if all_files!=set((BASE/"verified").rglob("*.json")) or len(list((BASE/"raw").glob("*.json")))!=len(rows):
        raise ValueError("Missing or extra records")
    if len(list((BASE/"rechecked").rglob("*.json")))!=counts["solved"]:
        raise ValueError("Unexpected rechecks")
    pin(BASE/"audit.json",dict(counts=counts,baseline=baseline,rechecked=counts["solved"]))


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--watch",action="store_true")
    audit(p.parse_args().watch)
