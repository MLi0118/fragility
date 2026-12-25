"""Check completed draws during a long generation pass before the final audit."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from audit_pilot import RUN, load, check, Decoder, checked_path
from verifier import Pool


class RetryPool(Pool):
    def check(self, statement, body, timeout=20):
        try:
            return super().check(statement, body, timeout)
        except RuntimeError as e:
            if "timed out" not in str(e):
                raise
            print("Retry after worker timeout", statement.split("theorem ")[1].split()[0], flush=True)
            return super().check(statement, body, timeout=120)


def main():
    rows = {r["key"]:r for r in load(RUN/"attempts.json")}
    draw_jobs = []
    for stage in ("primary","fresh"):
        plan = RUN / (stage+"-plan.json")
        if not plan.exists():
            continue
        jobs = load(plan)
        # At the end of each stage the main verifier owns the remaining jobs.
        if len([j for j in jobs if not (RUN/(j["key"]+".json")).exists()]) < 20:
            continue
        for j in jobs:
            key = j["key"]
            f = RUN/(key+".json")
            if f.exists() and not checked_path(f).exists():
                _,pid,attempt,i,_ = key.split("/")
                row = rows[pid+"/"+attempt]
                prefix = "".join(s["text"] for s in row["steps"][:int(i)])
                draw_jobs.append((key,row["statement"],prefix,j["limit"],f))
    if draw_jobs:
        decoder = Decoder()
        with RetryPool(2) as pool, ThreadPoolExecutor(2) as executor:
            list(executor.map(lambda job: check(job,pool,decoder), draw_jobs))
    for stage in ("primary","fresh"):
        paths = list((RUN/"checks"/stage).glob("*/*/*/*.json"))
        print(stage,len(paths),Counter(load(f)["status"] for f in paths))


if __name__=="__main__":
    main()
