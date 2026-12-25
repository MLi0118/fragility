"""Only pinned miniF2F validation declarations may enter this pilot."""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OPEN = "open BigOperators Real Nat Topology Rat"
PREAMBLE = f"import Mathlib\n\nset_option maxHeartbeats 0\n\n{OPEN}\n\n"


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def problems():
    index = (DATA / "Valid.lean").read_text()
    if digest(index) != "0de799e5ad23cb969fa6a2713653022cef2d75288751fa4ed5e976bb4273d015":
        raise ValueError("Wrong validation index")
    names = re.findall(r"^import MiniF2F\.Valid\.(\w+)$", index, re.M)
    if len(set(names)) != 244 or len(names) != 244:
        raise ValueError("Incomplete or duplicate validation IDs")
    rows = []
    seen = set()
    for name in sorted(names, key=lambda n: digest("pilot:" + n)):
        raw = (DATA / "Valid" / (name + ".lean")).read_text()
        head = PREAMBLE + "theorem " + name
        if not raw.startswith(head + " ") or not raw.strip().endswith(":= by sorry"):
            raise ValueError(name)
        target = raw[len(head):].strip().removesuffix(" sorry")
        target = target.replace("π", "Real.pi")
        if "sorry" in target:
            raise ValueError(name)
        key = digest(" ".join(target.split()))
        if key in seen:
            raise ValueError("Duplicate statement: " + name)
        seen.add(key)
        rows.append(dict(problem_id=name, split="valid", target_sha=key, source_sha=digest(raw),
                         statement=f"{OPEN}\n\ntheorem {name} {target}"))
    if digest("".join(r["source_sha"] for r in rows)) != "5b02de458ae856596ad08f76ebc2bcc845ba06eec9c57354017cf457c22106a0":
        raise ValueError("Validation snapshot changed")
    return rows


if __name__ == "__main__":
    from verifier import Pool
    with Pool() as pool:
        for row in problems():
            result = pool.check(row["statement"], "  skip")
            errors = [m["data"] for m in result["messages"] if m["severity"] == "error"]
            ok = len(errors) == 1 and errors[0].startswith("unsolved goals")
            print(json.dumps(dict(problem_id=row["problem_id"], ok=ok, errors=[] if ok else errors),
                             ensure_ascii=False), flush=True)
