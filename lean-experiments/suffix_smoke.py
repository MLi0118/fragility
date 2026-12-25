"""Short, separate continuation check on solved prefixes. Never used as labels."""
from pathlib import Path
import json

from collect_attempts import save
from generate import Prover
from labeling import split_at
from parsing import evaluate
from verifier import Pool


def main():
    root = Path("runs/cpu")
    records = json.loads((root/"checked/attempts.json").read_text())
    requests = []
    ids = []
    for r in records:
        if r["status"] == "solved" and len(r["steps"]) > 1:
            prefix, _ = split_at(r["steps"], len(r["steps"])-1)
            requests.append((r["statement"],prefix))
            ids.append(r["problem_id"])
    if not requests:
        raise RuntimeError("Need a verified multi-step example")
    file = root / "suffix-smoke.json"
    if not file.exists():
        output = Prover().batch(requests, 64, .7, 99187)
        save(file, dict(inputs=requests, draws=output, seed=99187, limit=64, temperature=.7))
    batch = json.loads(file.read_text())
    if batch["inputs"] != [list(x) for x in requests]:
        raise ValueError("Different smoke inputs")
    with Pool() as pool:
        checks = []
        for name, (stmt,prefix), draw in zip(ids,requests,batch["draws"],strict=True):
            check = evaluate(pool,stmt,draw,prefix)
            if not check["body"] or not check["body"].startswith(prefix):
                raise ValueError("Prefix mismatch")
            print(name, check["status"],draw["generated_tokens"])
            checks.append(check)
    save(file,dict(batch,checks=checks))


if __name__ == "__main__":
    main()
