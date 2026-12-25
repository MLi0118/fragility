from collections import Counter
import unittest
from unittest.mock import Mock
from audit_pilot import probes, outcome
from pilot_analysis import compare, replay
from parsing import inspect


class Pilot(unittest.TestCase):
    def test_budget(self):
        draws = [(100,200,False),(100,120,True)]
        self.assertEqual(replay(draws,519),(False,519))
        self.assertEqual(replay(draws,520),(True,520))
        self.assertEqual(replay(draws,420,True),(True,420))
        self.assertEqual(replay(draws,80),(False,0))

    def test_hindsight_bias(self):
        # Choosing based on scored suffixes gives a misleading perfect result.
        paths = [[(1,1,i%2==j) for i in range(8)] for j in (0,1)]
        table = compare([paths],16,False)
        self.assertEqual(table["hindsight"]["solved"],2)
        self.assertEqual(table["restart"]["solved"],1)
        self.assertEqual(table["split_draw"]["solved"],0)

    def test_probes(self):
        decoder = Mock()
        decoder.ids.side_effect = list
        body = "  -- Plan: a\n  have h : True := by trivial\n  exact h\n"
        r = dict(statement="theorem demo : True := by",body=body,steps=inspect(body),key="demo/0")
        jobs = [j for phase in ("primary","fresh") for i in (0,1)
                for j in probes(r,i,phase,decoder)]
        self.assertEqual(len(set(j[-1] for j in jobs)),32)
        self.assertEqual(len(set(j[0] for j in jobs)),32)
        for key,statement,prefix,limit,path in jobs:
            self.assertTrue(body.startswith(prefix))
            self.assertNotIn("exact h",prefix)
            self.assertEqual(limit,256)
        with self.assertRaises(ValueError):
            list(probes(r,2,"fresh",decoder))

    def test_unusable(self):
        self.assertIsNone(outcome(Counter(censored=8)))
        self.assertEqual(outcome(Counter(solved=1,failed=7)),1)
        with self.assertRaises(ValueError):
            outcome(Counter(failed=7))

    def test_partitions(self):
        from sensitivity import sensitivity
        h = [[(100,10,False)]*8,[(100,10,i in (0,5)) for i in range(8)]]
        # Separate the two successes so the selected cut also works on held-out draws.
        stats = sensitivity([h],1024)
        self.assertEqual(stats["solve_delta_counts"],{0:30,1:40})
