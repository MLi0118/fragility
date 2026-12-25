import copy
import random
import unittest
from unittest.mock import patch

import numpy as np
import torch

from phase3c_analysis import compare, matrix, records, replay, summarize
from phase3c_gpu import sample, cohort, seed, MAX
from phase3c_policy import crossfit, features, fold
from phase3c_verify import stops
from dataset import digest


def example(j,i):
    def part(n,ok,stopped):
        return dict(end=n,seconds=2,elapsed=n/100,ok=ok,
                    status="solved" if ok else "censored",stopped=stopped)
    return dict(pid=str(j),arm=i,key=f"{j}/{i}",live=True,group=fold(str(j)),
                features=[float(j%3==1),j%7],first=0,keep=i,new=1-i,prefill=.5,
                prefix=part(768,0,False),long=part(1300,i,True),fresh=part(620,1-i,True))


class Routing(unittest.TestCase):
    def test_disjoint(self):
        rows = cohort()
        self.assertEqual(len(rows),400)
        self.assertEqual(len(set(seed(r["problem_id"],i) for r in rows for i in (0,1))),800)

    def test_cuts(self):
        draws = [dict(tokens=[0]*k) for k in (768,1300)]
        self.assertEqual(list(stops(dict(draws=draws))),[(0,512),(0,768),(1,512),
            (1,768),(1,1024),(1,1300)])

    def test_prefix_only(self):
        class Fake:
            def decode(self,ts,**kwargs):
                return "".join(map(chr,ts))
        decoder = type("Decoder",(),dict(tokenizer=Fake()))
        def one(last):
            d = dict(tokens=[97]*768+[last]*768,nll=[.1]*768+[float(last)]*768,
                     times={str(i):i for i in (512,768,1024,1536)})
            pair = dict(draws=[d,d],prefill=.1,prompt_tokens=80)
            def check(pid,i,end,source):
                return dict(status="solved" if end>768 and last==98 else "censored",
                            offset=1,seconds=1,stopped=False,raw_sha=digest(Fake().decode(d["tokens"][:end])))
            with patch("phase3c_analysis.verified",side_effect=check):
                return list(records(decoder,dict(problem_id="abc"),pair,None))[2]
        a,b = one(98),one(99)
        self.assertEqual(a["cut"],768)
        self.assertNotEqual(a["keep"],b["keep"])
        self.assertEqual(a["features"],b["features"])

    def test_grouped(self):
        rows = [example(j,i) for j in range(75) for i in range(2)]
        preds,models = crossfit(rows)
        altered = copy.deepcopy(rows)
        for a in altered:
            if a["group"]==fold("1"):
                a.update(keep=1,new=0)
        preds2,models2 = crossfit(altered)
        self.assertEqual(models[str(fold("1"))],models2[str(fold("1"))])
        self.assertEqual(preds["1/0"],preds2["1/0"])
        self.assertEqual(preds["1/1"],preds2["1/1"])

    def test_times_and_caps(self):
        a = example(0,1)
        self.assertEqual(replay(a,"long",{})["total"],15.5)
        self.assertEqual(replay(a,"resume",{})["total"],17.5)
        self.assertEqual(replay(a,"two",{})["tokens"],1388)
        self.assertAlmostEqual(replay(a,"two",{})["total"],18.38)
        self.assertEqual(replay(a,"adaptive",{a["key"]:1})["solved"],1)
        self.assertEqual(replay(a,"adaptive",{a["key"]:-1})["solved"],0)
        a["fresh"]["end"] = MAX
        with self.assertRaises(ValueError):
            replay(a,"two",{})

    def test_stop(self):
        a = example(0,0)
        a.update(live=False,first=1)
        a["prefix"].update(ok=1,status="solved")
        self.assertEqual(replay(a,"adaptive",{})["action"],"stop")
        self.assertEqual(replay(a,"long",{})["action"],"long")
        self.assertEqual(replay(a,"two",{})["checks"],1)
        a.update(first=0)
        a["prefix"].update(ok=0,stopped=True,status="failed")
        for p in ("resume","adaptive","two","retry_eos"):
            self.assertEqual(replay(a,p,{})["action"],"new")

    def test_pairing(self):
        rows = [example(j,i) for j in range(50) for i in range(2)]
        report,_,eps = summarize(rows)
        self.assertEqual(report["oracle"]["solves"],100)
        self.assertEqual(report["long"]["solves"],50)
        self.assertEqual(report["two"]["vs"]["long"]["ci_pp"],[0.,0.])
        self.assertEqual(matrix(eps["two"]).shape,(50,7))

    def test_nucleus(self):
        logits = torch.tensor([float(i) for i in range(100)])
        x,y = random.Random(123),random.Random(123)
        a = [sample(logits,x) for _ in range(200)]
        self.assertEqual(a,[sample(logits,y) for _ in range(200)])
        self.assertEqual(set(k for k,v in a),{97,98,99})
        self.assertTrue(all(v>=0 for k,v in a))


if __name__=="__main__":
    unittest.main()
