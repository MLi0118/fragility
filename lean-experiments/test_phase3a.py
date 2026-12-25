import copy
import unittest

from dataset import digest
from hierarchy import tree
from phase3a import candidates,ActionDecoder
from phase3_data import interval,overlap
from phase3_analysis import replay,predict
from workbook import template,fields


class Spans(unittest.TestCase):
    def test_nested(self):
        lines=["  -- Plan: a","  have a : True := by","    have b : True := by",
               "      trivial","    exact b","  exact a"]
        body="\n".join(lines)
        def tactic(i,j):
            return dict(pos=dict(line=i+4,column=len(lines[i-1])-len(lines[i-1].lstrip())),
                        endPos=dict(line=j+4),tactic=lines[i-1].strip())
        nodes=tree(body,4,[tactic(i,j) for i,j in [(2,5),(3,4),(4,4),(5,5),(6,6),(3,3)]])
        self.assertEqual([n["depth"] for n in nodes],[0,1,2,1,0])
        record=dict(statement="header",body=body,status="failed",steps=[dict(end=5),dict(end=6)])
        trace=dict(source=digest("header\n"+body),nodes=nodes,errors=[4])
        options=list(candidates(record,trace))
        self.assertEqual([x[1] for x in options],[6,4,3])
        self.assertTrue(all(body.startswith(x[-1]) for x in options))
        self.assertNotIn("trivial",options[1][-1])

    def test_byte_prefix(self):
        d=ActionDecoder()
        tok=d.tokenizer
        x=d.ids("ℕ")
        # Force a split inside a Unicode glyph, even if its usual BPE is atomic.
        parts=[tok.token_to_id(chr(b)) for b in "中".encode()]
        if None in parts:
            parts=[tok.token_to_id(chr(b)) for b in "太".encode()]
        self.assertTrue(x and None not in parts)
        prefix=parts[:1]
        self.assertIn("\ufffd",tok.decode(prefix))
        ids=d.ids(d.prompt("example",prefix))
        self.assertEqual(ids[-1:],prefix)
        self.assertNotIn("\ufffd",tok.decode(ids+parts[1:]))


def fixture():
    rows,records=[],[]
    for i in range(6):
        pid=f"test_{i}"
        rows.extend([dict(problem_id=pid,generated_tokens=20,prompt_tokens=10,
                          status="solved" if i==0 else "failed") for _ in range(2)])
        for m in ("restart","nested"):
            samples=[dict(status="solved" if m=="nested" else "failed",generated_tokens=8,prompt_tokens=12)
                     for _ in range(4)]
            records.append(dict(problem_id=pid,key=pid+"/"+m,fold=i%3,family=m,base=10,
                                old_length=20,prompt_tokens=12,prompt_reused=10,depth=1,
                                initial_status="failed",samples=samples))
    return rows,records


class Evaluation(unittest.TestCase):
    def test_no_scoring_leak(self):
        rows,data=fixture()
        original=predict(data)
        first=replay(rows,data,original,False)
        changed=copy.deepcopy(data)
        for rec in changed:
            for sample in rec["samples"][2:]:
                sample.update(status="failed",generated_tokens=100)
        self.assertEqual(predict(changed),original)
        second=replay(rows,changed,original,False)
        for a,b in zip(first,second):
            for key in ("restart","selected","model"):
                self.assertEqual(a["results"][key]["choice"],b["results"][key]["choice"])
        self.assertEqual(len(first),12)
        self.assertEqual(first[0]["results"]["restart"]["cost"],60)
        self.assertEqual(first[-1]["results"]["restart"]["cost"],80)
        self.assertEqual(replay(rows,data,original,True)[-1]["results"]["restart"]["cost"],60)

    def test_grouped(self):
        rows,data=fixture()
        before=predict(data)
        for rec in data:
            if rec["fold"]==1:
                for s in rec["samples"]:
                    s.update(status="failed")
        after=predict(data)
        for r in data:
            if r["fold"]==1:
                self.assertEqual(before[r["key"]],after[r["key"]])
        data[1]["fold"]=1
        with self.assertRaises(ValueError):
            predict(data)

    def test_limits(self):
        self.assertEqual(overlap([1,2,3],[1,2,4]),2)
        self.assertEqual(overlap([1,2],[1]),1)
        self.assertGreater(interval(0,4)[1],.4)
        self.assertLess(interval(4,4)[0],.6)

    def test_screen(self):
        a=fields("theorem foo (a : ℕ) : a + 1 = 2 := by sorry")[1]
        b=fields("theorem bar (x : ℕ) : x+3=4 := by")[1]
        self.assertEqual(template(a),template(b))
        self.assertNotEqual(template(a),template("(x : ℕ) : x*3=4"))

    def test_no_sibling(self):
        rows,records=fixture()
        for j,r in enumerate(rows):
            r.update(key=r["problem_id"]+"/"+str(j%2))
        for r in records:
            r["original"]=r["problem_id"]+("/0" if r["family"]=="restart" else "/1")
        preds=predict(records)
        result=replay(rows,records,preds,False,early=True)
        self.assertEqual(len(result),10)
        self.assertTrue(all(e["results"]["oracle"]["solved"]==0 for e in result))
