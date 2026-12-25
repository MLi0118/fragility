"""Build a statements-only Lean-Workbook pool, screened against both miniF2F splits."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import unicodedata

from collect_attempts import save, pin, signature
from dataset import ROOT, OPEN, digest, problems

DEST = ROOT/"runs/phase3a/workbook"
SOURCE = Path.home()/".cache/huggingface/hub/datasets--internlm--Lean-Workbook/snapshots/2e066e310b2c6d2c27616927ae131f82901c8f1c/wkbk_1009.parquet"
TEST = Path(os.environ.get("MINIF2F_EXCLUSION",Path.home()/"melanieli_pf/proof-regeneration/external/Goedel-Prover-V2/dataset/minif2f.jsonl"))
FIELDS = re.compile(r"\btheorem\s+(\w+)\s*(.+)\s*:=\s*by\s*(?:sorry)?\s*\Z",re.S)
UNSAFE = re.compile(r"\b(?:sorry|admit|native_decide|run_tac|by|unsafe|example|def|axiom|theorem|set_option|instance|import|elab|macro|initialize|command_elab|run_cmd)\b|#|/-|--|`")
LEX = re.compile(r"\d+|[^\W\d]\w*|[^\s]", re.UNICODE)
SHORTHAND = re.compile(r"[a-zA-Z](?:_?\d+)?\Z")


def fields(text):
    match = FIELDS.search(text)
    if not match:
        raise ValueError("Missing theorem declaration")
    return match[1],match[2].strip()


def template(target):
    """Ignore user-chosen short variable names, spacing and numeric constants."""
    s = unicodedata.normalize("NFKC",target.replace("Real.pi","π").replace("→","->"))
    s = re.sub(r"(?<=[∑∏])\s*(\w+)\s+in\s+",r" \1 ∈ ",s)
    return tuple("NUM" if t.isdecimal() else "VAR" if SHORTHAND.fullmatch(t) else t
                 for t in LEX.findall(s))


def exclusion_targets():
    # No proof, solution, test score or test text is persisted.
    decls = [fields(x["statement"]) for x in problems()]
    reserved = set()
    with TEST.open() as stream:
        for line in stream:
            row = json.loads(line)
            if row["split"] != "test":
                raise ValueError("Wrong exclusion source")
            name,target=fields(row["formal_statement"])
            if name in reserved:
                raise ValueError("Repeated test ID")
            reserved.add(name)
            decls.append((name,target))
    if len(reserved)!=244 or len(decls)!=488:
        raise ValueError("Incomplete exclusion list")
    return decls


def main():
    import pyarrow.parquet as pq
    import rapidfuzz
    from rapidfuzz import process, fuzz
    sha=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    if sha!="80275c48d2ec0f989aadb248380f37b9da5131c48a17a7a92898f760c2c663f2":
        raise ValueError("Workbook snapshot changed")
    vocab={}
    def encode(target):
        return "".join(vocab.setdefault(t,chr(len(vocab)+256)) for t in template(target))
    excluded=exclusion_targets()
    blacklist = [encode(t) for _,t in excluded]
    reserved = {n for n,_ in excluded}
    rows = pq.read_table(SOURCE, columns=["id","formal_statement"]).to_pylist()
    unique={}
    for r in rows:
        key,stmt=fields(r["formal_statement"])
        if r["id"]!=key or not re.fullmatch(r"lean_workbook(?:_plus)?_\d+",key):
            raise ValueError("Unexpected ID")
        if unique.setdefault(key,stmt)!=stmt:
            raise ValueError("Conflicting definitions")
    counts = Counter()
    accepted,seen=[],[]
    exact=set()
    for key in sorted(unique,key=lambda k:digest("workbook-v1/"+k)):
        target=unique[key]
        if UNSAFE.search(target) or key in reserved:
            counts["unsupported_or_reserved"]+=1
            continue
        code=encode(target)
        if process.extractOne(code,blacklist,scorer=fuzz.ratio,score_cutoff=85):
            counts["benchmark_similar"]+=1
            continue
        if code in exact or process.extractOne(code,seen,scorer=fuzz.ratio,score_cutoff=94):
            counts["training_similar"]+=1
            continue
        exact.add(code)
        seen.append(code)
        accepted.append(dict(problem_id=key,split="workbook",template_sha=digest(str(template(target))),
                             statement=f"{OPEN}\n\ntheorem {key} {target} := by"))
    pin(DEST/"candidates.json",accepted)
    report=dict(input_rows=len(rows),unique_ids=len(unique),candidates=len(accepted),excluded=counts,
                source_sha=sha,benchmark_count=len(blacklist),rapidfuzz=rapidfuzz.__version__,
                code=signature("workbook.py","dataset.py"),candidates_sha=digest((DEST/"candidates.json").read_text()))
    pin(DEST/"screen.json",report)
    print(report)


if __name__=="__main__":
    main()
