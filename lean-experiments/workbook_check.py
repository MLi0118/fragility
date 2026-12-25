"""Lean header preflight. A retained statement still needs proof attempts and labels."""
from collections import Counter
import json

from collect_attempts import pin, save, signature
from dataset import digest
from workbook import DEST
from verifier import Pool


def check(pool,r):
    for timeout in (30,120):
        try:
            verdict = pool.check(r["statement"],"  skip",timeout)
            break
        except RuntimeError:
            if timeout==120:
                raise
    errors = [m["data"] for m in verdict.get("messages",[]) if m["severity"]=="error"]
    ok = len(errors)==1 and errors[0].startswith("unsolved goals") and not any(
        "sorry" in m["data"] for m in verdict.get("messages",[]))
    return dict(problem_id=r["problem_id"],ok=ok,
                reason=None if ok else next((e.splitlines()[0][:120] for e in errors if not
                                             e.startswith("unsolved goals")),"unexpected diagnostics"))


def main():
    screen=json.loads((DEST/"screen.json").read_text())
    data=(DEST/"candidates.json").read_text()
    if digest(data)!=screen["candidates_sha"]:
        raise ValueError("Workbook changed")
    pin(DEST/"preflight-config.json",dict(sha=screen["candidates_sha"],
        code=signature("workbook_check.py","verifier.py","parsing.py")))
    rows=json.loads(data)
    valid=[]
    reasons=Counter()
    with Pool() as pool:
        for i in range(0,len(rows),64):
            group=rows[i:i+64]
            file=DEST/"checks"/f"{i:05}.json"
            if not file.exists():
                save(file,[check(pool,r) for r in group])
            for c,r in zip(json.loads(file.read_text()),group,strict=True):
                if c["problem_id"]!=r["problem_id"]:
                    raise ValueError("Unexpected theorem")
                if c["ok"]:
                    valid.append(dict(r,fold=int(r["template_sha"][:8],16)%5))
                else:
                    reasons[c["reason"]]+=1
            print(i+len(group),len(valid),flush=True)
    pin(DEST/"statements.json", valid)
    save(DEST/"preflight.json",dict(checked=len(rows),retained=len(valid),excluded=sum(reasons.values()),
         common_errors=reasons.most_common(10),folds=Counter(r["fold"] for r in valid)))


if __name__=="__main__":
    main()
