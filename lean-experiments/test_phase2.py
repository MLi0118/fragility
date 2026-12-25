import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from dataset import problems
from labeling import Sampler, boundary, cap, split_at
from parsing import evaluate, inspect, parse
from phase2 import load, summary
from verifier import Pool

TARGET = "open Nat\n\ntheorem demo (n : ℕ) : n = n := by"
RAW = " prove reflexivity\n  have h : n = n := by\n    rfl\n  -- conclude\n  exact h\n```<|im_end|>"


def draw(text):
    return {"raw": text, "stopped": text.endswith("<|im_end|>")}


class Parsing(unittest.TestCase):
    def test_prefill(self):
        r = parse(draw(RAW))
        self.assertEqual(len(r["steps"]), 2)
        self.assertEqual(r["steps"][0]["end"], 3)
        prefix, rest = split_at(r["steps"], 1)
        self.assertEqual(prefix+rest, r["body"])
        self.assertTrue(prefix.endswith("    rfl\n"))
        self.assertNotIn("-- conclude", prefix)
        self.assertEqual(parse(draw(rest+"<|im_end|>"), prefix)["body"],r["body"])
        with self.assertRaises(ValueError):
            split_at(r["steps"], 2)

    def test_comment_nesting(self):
        body = "  /- a /- sorry -/ b -/\n  constructor\n  · trivial\n  · trivial\n"
        self.assertEqual(len(inspect(body)),1)
        self.assertEqual(inspect(body)[0]["text"],body)

    def test_rewrites_and_ambiguous(self):
        for s in ("\ntheorem demo : True := by trivial", "\n  sorry",
                  "\n  exact sorryAx _ true", "\n  native_decide", "\n  run_tac foo",
                  "\n  trivial\n  #eval 1", "\n  trivial\n```\nmore", "\n  /-",
                  "\n  rfl\n```\n```lean4\n  sorry", " plan only", "\n  -- no tactic"):
            self.assertNotEqual(parse(draw(s+"<|im_end|>"))["status"], "parsed", s)

    def test_lean(self):
        with Pool() as pool:
            self.assertEqual(evaluate(pool,TARGET,draw(RAW))["status"],"solved")
            for stopped in (True,False):
                raw = RAW.replace("exact h","exact True.intro")
                if not stopped:
                    raw = raw.split("```")[0]
                out = evaluate(pool,TARGET,draw(raw))
                self.assertEqual(out["status"],"failed" if stopped else "censored")
                self.assertEqual(out["macro_error_step"],2)
            # A successful prefix may end immediately, but may not be replaced.
            prefix = "  rfl\n"
            self.assertEqual(evaluate(pool,TARGET,draw("```<|im_end|>"),prefix)["status"],"solved")
            self.assertNotEqual(evaluate(pool,TARGET,draw("\ntheorem x : True := by trivial"),prefix)["status"],"solved")


class Labeling(unittest.TestCase):
    def test_all_monotone_boundaries(self):
        for n in range(1,33):
            for i in range(1,n+1):
                calls = []
                def probe(j, phase):
                    self.assertLess(j,n)
                    calls.append((j,phase))
                    return int(j<i)
                a = boundary(n,probe)
                self.assertEqual((a["binary"],a["exhaustive"],a["fragile"]),(i,i,i))
                self.assertEqual(len(calls),len(set(calls)))
                self.assertIn((i-1,"fresh"),calls)
                if i<n:
                    self.assertIn((i,"fresh"),calls)
                calls.clear()
                b = boundary(n,probe,audit=False)
                self.assertEqual(b["fragile"],i)
                self.assertLessEqual(len(calls),3+(n-1).bit_length())

    def test_abstain(self):
        x = boundary(4,lambda i,p: [3,0,1,0][i])
        self.assertEqual((x["status"],x["binary"],x["exhaustive"]),("nonmonotone",3,1))
        self.assertIsNone(x["fragile"])
        self.assertEqual(boundary(3,lambda i,p: 0)["status"],"unrecoverable")
        self.assertEqual(boundary(3,lambda i,p: None)["status"],"unusable_probe")
        self.assertEqual(boundary(3,lambda i,p: int(p=="primary"))["status"],"unstable")
        self.assertEqual(boundary(3,lambda i,p: int(i==0 or p=="fresh"))["status"],"unstable")
        self.assertEqual([cap(i) for i in (1,500,2000)],[256,1000,2048])

    def test_end_to_end_controlled(self):
        # Deliberately broken intermediate claim. Only a restart can succeed.
        fake = Mock()
        fake.ids.side_effect = list
        seeds = set()
        def batch(reqs,limit,temp,seed):
            self.assertNotIn(seed,seeds)
            seeds.add(seed)
            self.assertEqual(limit,256)
            return [draw(("  exact h" if prefix else " reflexivity\n  rfl")+"\n```<|im_end|>")
                    for stmt,prefix in reqs]
        fake.batch.side_effect = batch
        with Pool() as pool, tempfile.TemporaryDirectory() as tmp:
            bad = draw(" plan\n  have h : False := by trivial\n  exact h\n```<|im_end|>")
            sample = dict(statement=TARGET,problem_id="fixture",attempt=0,**evaluate(pool,TARGET,bad))
            self.assertEqual(sample["status"],"failed")
            sampler = Sampler(fake,pool,tmp,sample,3)
            a = boundary(2,sampler)
            self.assertEqual(a["fragile"],1)
            self.assertEqual(a["fresh"],{0:8,1:0})
            self.assertEqual(a,boundary(2,sampler))
            self.assertEqual(len(seeds),12)


class Dataset(unittest.TestCase):
    def test_validation_only(self):
        rows = problems()
        self.assertEqual(len(rows),244)
        self.assertEqual(len({x["target_sha"] for x in rows}),244)
        for x in rows:
            self.assertEqual(x["split"], "valid")
            self.assertNotIn("sorry",x["statement"])
            self.assertNotIn("import",x["statement"])

    def test_wrong_split_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path/"manifest.json").write_text(json.dumps(dict(split="test",count=1)))
            with self.assertRaises(ValueError):
                load(path)


class Grouping(unittest.TestCase):
    def test_partition(self):
        from folds import partition
        rows = problems()[:30]*4
        for fold in range(5):
            fit, val = partition(rows,fold)
            self.assertEqual(len(val),24)
            self.assertFalse({r["problem_id"] for r in fit} & {r["problem_id"] for r in val})
        with self.assertRaises(ValueError):
            partition([dict(rows[0],split="test")],0)

class Accounting(unittest.TestCase):
    def test_resource_failure(self):
        pool = Mock()
        pool.check.return_value = dict(ok=False, messages=[dict(severity="error",data="(deterministic timeout)")])
        self.assertEqual(evaluate(pool,TARGET,draw(RAW))["status"],"resource_failure")

    def test_all_attempts_retained(self):
        report = summary([dict(problem_id="a",attempt=i,status=s,generated_tokens=10,
                               prompt_tokens=20,stopped=i!=2)
                          for i,s in enumerate(["solved","failed","censored","malformed"])],[])
        self.assertEqual(report["attempts"],4)
        self.assertEqual(report["pending"],1)
        self.assertEqual(report["generated_tokens"],40)
        self.assertEqual(report["token_limit_hits"],1)
