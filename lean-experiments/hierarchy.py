"""Line-aligned Lean tactic trees, separate from outcome data."""
from pathlib import Path
import json

from collect_attempts import save, pin
from dataset import digest, ROOT, problems
from verifier import Pool

PILOT = ROOT / "runs/phase2b"
RUN = ROOT / "runs/phase3a"


def read(path):
    return json.loads(path.read_text())


def originals():
    rows = read(PILOT/"attempts.json")
    targets = problems()[:30]
    if [(x["problem_id"], x["statement"], x["attempt"], x["split"]) for x in rows] != [
            (t["problem_id"],t["statement"],i,"valid") for t in targets for i in range(2)]:
        raise ValueError("Unexpected development cohort")
    for x in rows:
        raw = PILOT/"initial"/(x["key"]+".json")
        if digest(raw.read_text()) != x["source"] or not all(x[k]==v for k,v in read(raw).items()):
            raise ValueError("Pilot draw changed")
    return rows


def tree(body, offset, tactics):
    """Collapse identical starts and ignore synthetic/inline expansions.
    Intervals are one-based inclusive lines in the body, not the whole Lean file.
    """
    lines = body.split("\n")
    ends = {}
    for t in tactics:
        start = t["pos"]["line"]-offset
        end = t["endPos"]["line"]-offset
        col = t["pos"]["column"]
        if not 1 <= start <= end <= len(lines):
            continue
        s = lines[start-1]
        head = s[col:].strip()
        if s[:col].strip() or not head or head.startswith(("|","<;>","·","--")):
            continue
        if t["tactic"].strip().split()[:1] != head.split()[:1]:
            continue
        ends[start] = max(end, ends.get(start,0))
    stack, nodes = [], []
    for start,end in sorted(ends.items()):
        while stack and end > stack[-1]["end"]:
            stack.pop()
        node = dict(start=start,end=end,depth=len(stack),
                    parent=stack[-1]["start"] if stack else None)
        nodes.append(node)
        stack.append(node)
    return nodes


def trace(r, worker):
    # Keep an incomplete Unicode code point out of Lean. Exact continuation uses
    # the original model token IDs, never this display-only replacement string.
    body = r["body"] or ("  -- Plan:"+r["raw"].removesuffix("\ufffd"))
    source = r["statement"]+"\n"+body
    offset = r["statement"].count("\n")+1
    reply = worker.request(dict(env=0,cmd=source,allTactics=True),120)
    if "env" not in reply:
        raise RuntimeError(reply)
    nodes = tree(body,offset,reply.get("tactics",[]))
    errors = [m["pos"]["line"]-offset for m in reply.get("messages",[])
              if m["severity"]=="error"]
    return dict(source=digest(source),nodes=nodes,errors=errors)


def main():
    with Pool() as pool:
        worker=pool.workers[0]
        worker.run("theorem init_probe : True := by trivial",60,"init_probe")
        for r in originals():
            if r["status"]!="failed" and r["stopped"]:
                continue
            path=RUN/"trees"/(r["key"]+".json")
            if not path.exists():
                save(path,trace(r,worker))
            t=read(path)
            print(r["key"],len(t["nodes"]),max([n["depth"] for n in t["nodes"]],default=0),
                  t["errors"][:6],flush=True)


if __name__=="__main__":
    main()
