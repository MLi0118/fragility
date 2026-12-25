"""Small auditable exports, without model outputs in pre-decision features."""
import csv
from collections import Counter
from hierarchy import read, RUN, originals
from dataset import digest
from collect_attempts import save, signature


def export():
    rows=originals()
    records=read(RUN/"prefixes.json")
    features=read(RUN/"actions.json")
    results=read(RUN/"results.json")
    seeds=[d["seed"] for a in records for d in a["samples"]]
    assert len(seeds)==len(set(seeds))==328
    assert len({a["prompt_sha"] for a in records})==82
    assert all(a["key"]==b["key"] and a["fold"]==b["fold"] for a,b in zip(records,features,strict=True))
    assert all(len({r["fold"] for r in records if r["problem_id"]==pid})==1 for pid in {r["problem_id"] for r in records})
    assert sum(a["successes"] for a in records)==results["total"]["successes"]
    header=["key","problem_id","fold","method","depth","line","prompt_tokens","prompt_reused",
            "limit","successes","draws","rate","lower95","upper95","generated","prefill","cap_hits",
            "verified_per_1k_tokens"]
    with (RUN/"prefixes.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=header,extrasaction="ignore")
        w.writeheader()
        for a in records:
            w.writerow(dict(a,lower95=a["wilson95"][0],upper95=a["wilson95"][1]))
    with (RUN/"comparison.csv").open("w",newline="") as f:
        w=csv.writer(f)
        w.writerow(["scenario","policy","successes","replays","token_units_per_solve","relative_savings",
                    "savings_ci_low","savings_ci_high","solve_delta_low","solve_delta_high"])
        for mode in ("full","cached","early_full","early_cached"):
            for k,x in results[mode].items():
                w.writerow([mode,k,x["solved"],x["episodes"],x["cost_per_solve"],x["relative_savings"],
                            *x["savings_ci"],*x["solve_delta_ci"]])
    wb=read(RUN/"workbook/statements.json")
    assert len(wb)==len({r["problem_id"] for r in wb})==len({r["template_sha"] for r in wb})==11287
    assert not {r["problem_id"] for r in wb}&{r["problem_id"] for r in rows}
    for r in wb:
        if set(r)!={"problem_id","split","statement","template_sha","fold"} or not r["statement"].endswith(":= by"):
            raise ValueError("Wrong training fields")
    files=["results.json","sensitivity.json","workbook/statements.json","actions.json","prefixes.json",
           "prefixes.csv","comparison.csv","historical-prefixes.json","grouped_predictions.json"]
    save(RUN/"artifacts.json",dict(hashes={k:digest((RUN/k).read_text()) for k in files},
         code=signature("phase3_data.py","phase3_analysis.py","phase3_sensitivity.py","phase3_export.py",
                        "phase3_check.py","run_phase3a.py","phase3a.py","hierarchy.py","workbook_check.py","workbook.py")))
    print("Checked distinct draws, problem groups, workbook IDs, template uniqueness and result totals.")


if __name__=="__main__":
    export()
