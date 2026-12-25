"""Read-only diagnostic of how much the top-level segmentation compresses.
No full-response goals or probe outcomes enter features. No labels are changed.
"""
import json
from pathlib import Path
from statistics import median
from verifier import Pool
from collect_attempts import save

RUN = Path("runs/phase2b")


def diagnostic(record, trace):
    offset = record["statement"].count("\n")+1
    body = record["body"].splitlines()
    starts = set()
    for t in trace:
        line = t["pos"]["line"] - offset
        col = t["pos"]["column"]
        if not 1 <= line <= len(body):
            continue
        raw = body[line-1]
        # Ignore generated macro expansions, compound tactics and inline subterms.
        if raw[:col].strip() or not raw[col:].strip() or raw[col:].startswith(("|","<;>")):
            continue
        if t["tactic"].strip().split()[:1] != raw[col:].strip().split()[:1]:
            continue
        starts.add(line)
    spans = record["steps"]
    counts = [sum(s["start"]<=i<=s["end"] for i in starts) for s in spans]
    return dict(key=record["key"],steps=len(spans),first_lines=len(spans[0]["text"].splitlines()),
                body_lines=len(body), tactic_lines=sorted(starts),per_step=counts,
                error_step=record["macro_error_step"])


def main():
    results = []
    with Pool() as pool:
        worker = pool.workers[0]
        worker.run("theorem warm : True := by trivial",20,"warm")
        for r in json.loads((RUN/"attempts.json").read_text()):
            if r["status"]!="failed":
                continue
            reply = worker.request(dict(env=0,cmd=r["statement"]+"\n"+r["body"],allTactics=True),60)
            if not reply.get("tactics") or not any(m["severity"]=="error" for m in reply["messages"]):
                raise RuntimeError(r["key"])
            results.append(diagnostic(r,reply["tactics"]))
    stats = dict(attempts=results, median_steps=median(x["steps"] for x in results),
                 median_tactic_lines=median(len(x["tactic_lines"]) for x in results),
                 first_step_majority=sum(x["first_lines"]>x["body_lines"]/2 for x in results),
                 first_error=sum(x["error_step"]==1 for x in results))
    save(RUN/"segmentation.json",stats)
    print({k:v for k,v in stats.items() if k!="attempts"})


if __name__=="__main__":
    main()
