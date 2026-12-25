"""Check provenance and re-run every accepted declaration in fresh Lean workers."""
from collections import Counter
from hashlib import sha256

from collect_attempts import pin, save, signature
from hierarchy import read
from phase3b import (BASE, LIMIT, ActionDecoder, Pool, assemble, check, file_for,
                     freeze, job, make_plan, requests)


def main():
    rows = freeze()
    decoder = ActionDecoder()
    pin(BASE/"collection.json",signature("phase3b.py","phase3_data.py"))
    pin(BASE/"analysis.json",signature("phase3b_analysis.py","phase3_analysis.py"))
    plan = make_plan(decoder,rows)
    jobs = [job(r,"initial",0) for r in rows]+requests(rows,plan)
    for group in ("raw","verified"):
        if set((BASE/group).rglob("*.json")) != {file_for(j,group) for j in jobs}:
            raise ValueError("Missing or extra draw in "+group)
    assemble(rows,plan,decoder)  # checks exact match against saved table
    data = read(BASE/"trials.json")
    draws = [d for r in data for d in (r["initial"],r["delay"],
             *(d for ds in r["actions"].values() for d in ds)) if d]
    if len(set(d["seed"] for d in draws)) != len(jobs):
        raise ValueError("Seed collision or missing draw")
    clipped = {d["key"]:d["capped_tokens"] for d in draws if d["capped_tokens"] < d["generated"]}
    if set((BASE/"capped").rglob("*.json"))!={file_for(j,"capped") for j in jobs if j[0] in clipped}:
        raise ValueError("Incorrect alternate budget coverage")
    counts = Counter()
    with Pool() as pool:
        for j in reversed(jobs):
            for sub,limit in [("verified",None)]+([("capped",clipped[j[0]])] if j[0] in clipped else []):
                v = read(file_for(j,sub))
                if v["status"]!="solved":
                    continue
                again = check(pool,decoder,j,limit,force=True)
                if (again["status"]!="solved" or again["body"]!=v["body"] or
                        again["verification"]["audit"]!=v["verification"]["audit"]):
                    raise ValueError("Disagreement on "+j[0])
                counts[sub]+=1
    save(BASE/"audit.json",dict(reverified=counts,unique_seeds=len(draws),
                               alternate_checks=len(clipped),code=signature("audit_phase3b.py")))
    hashes = {str(p.relative_to(BASE)):sha256(p.read_bytes()).hexdigest()
              for p in sorted(BASE.rglob("*")) if p.is_file() and p.name!="artifacts.json"}
    save(BASE/"artifacts.json",hashes)
    print("Matched all",counts,len(hashes),"files")


if __name__=="__main__":
    main()
