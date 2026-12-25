"""Fresh, equal-cap action probes on the frozen validation pilot."""
from collections import Counter
import sys
from collect_attempts import pin, signature
from dataset import digest
from hierarchy import RUN, PILOT, originals, read
from pilot_cpu import Decoder, WEIGHTS

DRAWS = 4
LIMIT = 1024


def candidates(row, tree):
    """Choose before observing any new outcomes. Prefix boundaries are line starts."""
    text = row["body"] or ("  -- Plan:"+row["raw"].removesuffix("\ufffd"))
    if digest(row["statement"]+"\n"+text) != tree["source"]:
        raise ValueError("Stale Lean trace")
    lines = text.splitlines(keepends=True)
    top = {s["end"]+1 for s in row.get("steps",[])[:-1]}
    if row["status"]=="failed":
        for i,line in enumerate(sorted(top),1):
            yield f"top{i}",line,0,"".join(lines[:line-1])
    # Keep the last nested position at or before the first reported error.
    # An early ancestor offers a separate chance to replace the suspect subproof.
    errors = [i for i in tree["errors"] if i>0]
    stop = min(errors[0],len(lines)) if errors else len(lines)
    nodes = {n["start"]:n for n in tree["nodes"] if n["start"]<=stop}
    valid = [i for i,n in nodes.items() if n["depth"] and i not in top]
    if valid:
        line = max(valid)
        yield "nested",line,nodes[line]["depth"],"".join(lines[:line-1])
        if row["status"]=="failed":
            earlier = nodes[line]["parent"]
            if earlier not in valid:
                earlier = min(valid)
            if earlier != line:
                yield "backoff",earlier,nodes[earlier]["depth"],"".join(lines[:earlier-1])


class ActionDecoder(Decoder):
    def prompt(self,statement,prefix=""):
        if isinstance(prefix,list):
            return super().ids(super().prompt(statement,""))+prefix
        return super().prompt(statement,prefix)

    def ids(self,text):
        return text if isinstance(text,list) else super().ids(text)


def make_plan(rows, decoder):
    solved = {r["problem_id"] for r in rows if r["status"]=="solved"}
    actions = []
    restarted = set()
    seen = set()
    for r in rows:
        pid = r["problem_id"]
        relevant = r["status"]=="failed" or not r["stopped"]
        options = []
        if pid not in restarted and (pid not in solved or relevant):
            options.append(("restart",1,0,""))
            restarted.add(pid)
        if relevant:
            if not r["stopped"]:
                options.append(("continue",None,None,r["token_ids"]))
            options.extend(candidates(r,read(RUN/"trees"/(r["key"]+".json"))))
        for method,line,depth,prefix in options:
            ids = decoder.ids(decoder.prompt(r["statement"],prefix))
            fingerprint = digest(str(ids))
            if fingerprint in seen:
                raise ValueError("Duplicate action prompt")
            seen.add(fingerprint)
            if len(ids)+LIMIT>3328:
                raise ValueError("Context overflow")
            actions.append(dict(key=r["key"]+"/"+method,problem_id=pid,fold=r["fold"],
                method=method,prefix=prefix,line=line,depth=depth,prompt_sha=fingerprint,
                prompt_tokens=len(ids),original=r["key"]))
    return actions


def plan(decoder):
    rows = originals()
    pin(RUN/"protocol.json",dict(draws=DRAWS,limit=LIMIT,weights=WEIGHTS,
        pilot=digest((PILOT/"attempts.json").read_text()),split="valid",
        sampling=dict(temperature=.7,top_k=20,top_p=.95),select=[0,1],score=[2,3],
        code=signature("hierarchy.py","phase3a.py","pilot_cpu.py","generate.py","decode.cpp",
                       "parsing.py","verifier.py","dataset.py")))
    actions = make_plan(rows,decoder)
    pin(RUN/"actions.json",actions)
    return rows,actions


def jobs(rows,actions):
    lookup = {r["key"]:r for r in rows}
    # Long generations first to minimize time spent with idle slots.
    priority = {"restart":0,"continue":1,"nested":2,"backoff":3}
    for a in sorted(actions,key=lambda a:(priority.get(a["method"],4),a["prompt_tokens"])):
        r=lookup[a["original"]]
        for draw in range(DRAWS):
            key=f'3a/{a["key"]}/{draw}'
            yield key,r["statement"],a["prefix"],LIMIT,RUN/"raw"/(key+".json")


def main():
    d=ActionDecoder()
    rows,actions=plan(d)
    requests=list(jobs(rows,actions))
    print(len(requests),Counter(a["method"] for a in actions),flush=True)
    seeds={int(digest("phase2b/"+k)[:8],16) for k,*_ in requests}
    old={read(f)["seed"] for s in ("initial","primary","fresh") for f in (PILOT/s).rglob("*.json")}
    if seeds & old or len(seeds)!=len(requests):
        raise ValueError("Overlapping sample seeds")
    if "--plan" not in sys.argv:
        d.run(requests,RUN/"decoder.log")


if __name__=="__main__":
    main()
