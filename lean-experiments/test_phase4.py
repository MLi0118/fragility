import unittest
from unittest.mock import patch

from phase4 import CPU,SEEDS,T,cohort
from phase4_check import materialize,endpoints
from phase4_analysis import observations,summarize,confirm,cp


class Study(unittest.TestCase):
    def test_exact_tokens(self):
        for name in ("goedel","deepseek"):
            d = CPU(name)
            s = "  have h : ℕ := 42\n"
            ids = d.ids(s)
            self.assertEqual(materialize(d,ids)["raw"],s)
            self.assertEqual(materialize(d,ids+[d.eos[0]])["raw"],s+"<|im_end|>")
            a = d.request(dict(statement="dummy",problem_id="demo"),"keep1",[11]*T)
            self.assertEqual(a[1][-T:],[11]*T)
            self.assertEqual(a[0]["cap"],T)

    def test_endpoints(self):
        self.assertEqual(endpoints([2]*768,"a"),[256,512,768])
        self.assertEqual(endpoints([2]*768,"new1"),[768])

    def test_generalization(self):
        rows = cohort()
        self.assertEqual(len(rows),240)
        self.assertEqual(sum(r["split"]=="workbook" for r in rows),120)

    def test_counterfactual(self):
        cpu = CPU("goedel")
        r = dict(statement="theorem A : True := by",problem_id="A",split="valid")
        def validate(j):
            k = j[0]["arm"]
            n = 1100 if k=="a" else 300
            return [42]*(n-1)+[cpu.eos[0]]
        def verdict(cpu,r,k,end,ids):
            stopped = ids[-1] in cpu.eos
            return dict(end=end,status="solved" if stopped and k in ("a","new1") else "failed",
                        stopped=stopped,offset=1)
        with patch.object(cpu,"validate",side_effect=validate),patch("phase4_analysis.read_check",side_effect=verdict),patch("phase4_analysis.estimate",return_value=1):
            rows,rep = observations(cpu,r,None)
        self.assertEqual(rep["keep"],[1,0,0])
        self.assertEqual(rep["new"],[0,1,0])
        a,b = rows[:2]
        self.assertEqual((a["adaptive"],a["two"],a["long"]),(1,0,1))
        self.assertEqual(a["adaptive_tokens"],1100)
        self.assertEqual(a["two_tokens"],1068)
        self.assertEqual(b["adaptive_tokens"],1068)
        self.assertEqual((b["live"],b["adaptive"]),(0,0))
        result = summarize(rows[:2])
        self.assertEqual(result["upper"]["change_pp"],50)
        self.assertEqual(confirm([rep])["10"]["negative"],1)

    def test_no_zero_width_conclusion(self):
        self.assertGreater(cp(0,120),.02)
        self.assertGreater(cp(0,120,.05/4),.03)
