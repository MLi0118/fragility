"""Offline consistency checks independent of the replay code."""
from collections import Counter
import csv
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).parent/"runs/phase4"


@unittest.skipUnless((ROOT/"sensitivity.json").exists(),"requires the Phase 4 archive")
class Evidence(unittest.TestCase):
    def test_files(self):
        seeds = set()
        for m in ("goedel","deepseek","concise"):
            p = ROOT/m
            files = list((p/"raw").glob("*/*.json"))
            n = 0
            for tag in ("initial","extra") if m!="concise" else ("initial",):
                audit = json.loads((p/(tag+"_audit.json")).read_text())
                counts = json.loads((p/(tag+"_checks.json")).read_text())
                self.assertEqual(audit["matched"],counts["solved"])
                n+=audit["n"]
            self.assertEqual(n,len(files))
            for f in files:
                row = json.loads(f.read_text())
                if m=="concise":
                    original = json.loads((ROOT/"goedel"/"raw"/f.parent.name/f.name).read_text())
                    self.assertEqual(original["seed"],row["seed"])
                    self.assertNotEqual(original["prompt_sha"],row["prompt_sha"])
                else:
                    self.assertNotIn(row["seed"],seeds)
                    seeds.add(row["seed"])

    def test_decisions(self):
        for m in ("goedel","deepseek"):
            p = ROOT/m
            with (p/"episodes.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows),480*7)
            for r in rows:
                if int(r["live"]):
                    self.assertEqual(r["adaptive"],r["long"] if float(r["score"])>0 else r["second"])
                    self.assertEqual(r["upper"],max(r["long"],r["second"]))
                else:
                    self.assertEqual(r["resume"],r["two"])
                    self.assertEqual(r["adaptive"],r["two"])
                for k,v in r.items():
                    if k.endswith("_tokens"):
                        self.assertLessEqual(int(v),int(r["t"])+int(r["budget"]))
            eligible = {r["pid"] for r in rows if r["t"]=="768" and r["arm"]=="a" and r["live"]=="1"}
            repeats = json.loads((p/"repeats.json").read_text())
            self.assertEqual(eligible,{x["pid"] for x in repeats})
            for r in repeats:
                for key in ("keep","new"):
                    for i in (1,2):
                        f, = (p/"verified"/r["pid"]).glob(f"{key}{i}_*.json")
                        self.assertEqual(r[key][i],json.loads(f.read_text())["status"]=="solved")
