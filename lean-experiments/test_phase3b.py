import copy
import unittest

from dataset import digest
from parsing import inspect
from phase3b import options, preferred, requests
from phase3b_analysis import analyze, diag, episode, model_choices, select


def sample(ok=False,cost=10):
    status = "solved" if ok else "failed"
    return dict(status=status,prompt=10,generated=cost,shared=10,
                capped_status=status,capped_tokens=cost)


def row(i=0):
    return dict(problem_id=f"case{i}",initial=sample(),delay=sample(),
                preferred="nested",actions={"restart":[sample() for _ in range(4)],
                                            "nested":[sample(True,20) for _ in range(4)]})


class Gates(unittest.TestCase):
    def test_cut(self):
        body="  -- Plan: proof\n  intro h\n  have q : True := by\n    exact h\n  exact q"
        r=dict(body=body,steps=inspect(body),macro_error_step=2,status="failed",
               statement="test",stopped=True)
        t=dict(source=digest("test\n"+body),errors=[4],
               nodes=[dict(start=4,depth=1,parent=3),dict(start=5,depth=1,parent=3)])
        result=options(r,t)
        self.assertEqual(result["top"],"  -- Plan: proof\n  intro h\n")
        self.assertTrue(result["nested"].endswith("by\n"))
        self.assertEqual(preferred(result),"nested")
        self.assertEqual(options(dict(r,macro_error_step=1)),{"restart":""})
        self.assertEqual(options(dict(r,status="solved",stopped=False)),{})
        self.assertEqual(options(dict(r,status="empty")),{"restart":""})
        self.assertEqual(options(dict(r,stopped=False,token_ids=[99]))["continue"],[99])

    def test_unique(self):
        p=dict(problem_id="x",preferred="continue",choices={"restart":"","continue":[3]})
        jobs=requests([dict(problem_id="x",statement="fixed")],[p])
        self.assertEqual(len(jobs),9)
        self.assertEqual(len(set(j[0] for j in jobs)),9)
        self.assertTrue(all(j[1]=="fixed" for j in jobs))

    def test_cost(self):
        r=row()
        self.assertEqual(episode(r,0,"primary"),(1,50))
        self.assertEqual(episode(r,0,"primary","cache"),(1,40))
        self.assertEqual(episode(r,0,"primary",order="first"),(1,50))
        self.assertEqual(episode(r,0,"primary",order="last"),(1,70))
        r["actions"]["nested"][0].update(capped_status="failed",capped_tokens=5)
        self.assertEqual(episode(r,0,"primary","ceiling"),(0,35))
        r["delay"]=sample(True)
        self.assertEqual(episode(r,0,"restart",delay=True),(1,40))
        self.assertEqual(episode(r,0,"restart"),(0,40))
        r["initial"]=sample(True)
        self.assertEqual(episode(r,0,"restart",delay=True),(1,20))

    def test_no_leakage(self):
        data=[row(i) for i in range(40)]
        alt=copy.deepcopy(data)
        for r in alt:
            r["delay"]=sample(True)
            r["actions"]["nested"][2:]=[sample(),sample()]
        self.assertEqual(model_choices(data),model_choices(alt))
        self.assertEqual(select(data[0]),select(alt[0]))
        alt[0]["actions"]["nested"]=[sample() for _ in range(4)]
        for name in ("restart","nested"):
            k="case0/"+name
            self.assertEqual(model_choices(data)[1][k],model_choices(alt)[1][k])

    def test_restart_noise(self):
        r=row()
        r["actions"]["nested"]=[sample(True),sample(),sample(),sample()]
        stats,_=diag([r])
        self.assertEqual(stats["squared_gap"]["mean"],0)
        self.assertEqual(stats["incremental"]["mean"],.25)

    def test_whole_problem(self):
        data=[row(i) for i in range(20)]
        for r in data[:10]:
            r.update(initial=sample(True),actions={},preferred=None,delay=None)
        for r in data[10:15]:
            r.update(delay=sample(True))
        report,_,_=analyze(data)
        self.assertEqual(report["full"]["primary"]["delta_pp"],50)
        self.assertEqual(report["delayed"]["delta_pp"],25)
        self.assertEqual(report["groups"]["survivor"]["delta_pp"],100)
        self.assertEqual(report["groups"]["eligible"]["n"],10)
        self.assertEqual(report["order_full"]["delta_pp"],0)
