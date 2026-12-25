"""Check recorded policy decisions, trial counts, caps and verification."""
from collections import Counter
import csv
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).parent/"runs/phase3c"


def read(name):
    return json.loads((ROOT/name).read_text())


@unittest.skipUnless((ROOT/"sensitivity.json").exists(),"requires Phase 3C outputs")
class Phase3CArchive(unittest.TestCase):
    def test_budgets(self):
        results = read("results.json")
        totals = Counter()
        seen = set()
        with open(ROOT/"episodes.csv") as f:
            for e in csv.DictReader(f):
                k = (e["checkpoint"],e["policy"])
                key = (*k,e["problem_id"],e["arm"])
                self.assertNotIn(key,seen)
                seen.add(key)
                self.assertLessEqual(int(e["tokens"]),1536)
                self.assertAlmostEqual(float(e["total"]),float(e["generation"])+float(e["verification"]))
                totals[k] += int(e["solved"])
        self.assertEqual(len(seen),3*7*400*2)
        for (t,p),wins in totals.items():
            self.assertEqual(results[t][p]["solves"],wins)

    def test_heldout(self):
        models = read("models.json")
        for t,rows in read("decisions.json").items():
            live = [a for a in rows if a["live"]]
            self.assertEqual(len(live),len(models[t]["predictions"]))
            for a in live:
                model = models[t]["models"][str(a["group"])]
                self.assertEqual(model["train_size"],sum(x["group"]!=a["group"] for x in live))
                score = model["intercept"]+sum((x-c)/s*b for x,c,s,b in zip(
                    a["features"],model["center"],model["scale"],model["coeff"],strict=True))
                self.assertAlmostEqual(models[t]["predictions"][a["key"]],score)

    def test_audit(self):
        audit = read("audit.json")
        self.assertEqual(audit["counts"],read("checks.json"))
        self.assertEqual(len(list((ROOT/"rechecked").rglob("*.json"))),audit["counts"]["solved"])
        for t,counts in audit["baseline"].items():
            for p,n in counts.items():
                self.assertEqual(read("results.json")[t][p]["solves"],n)


if __name__=="__main__":
    unittest.main()
