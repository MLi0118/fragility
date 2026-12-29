"""Run with python -B -m unittest test_generation from this directory."""

import json
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from generation import ARMS, steer, summarize
from online import cases
from prover import Decoder, contexts, core_jobs, core_problem, select

ROOT = Path(__file__).resolve().parent / "results" / "online"


class Tests(unittest.TestCase):
    def test_zero(self):
        base = np.array([-1.0, 0.0])
        for name in ("repulsive", "value", "combined"):
            np.testing.assert_array_equal(
                steer(base, np.array([1, 0]), np.array([0, 1]), name, 0.0), base
            )

    def test_prefix(self):
        h = [[1, 2, 3, 4, 1, 2, 3, 4], [1, 2, 3, 5]]
        index = contexts(h)
        self.assertEqual(dict(index[1, 2, 3]), {4: 1, 5: 1})
        self.assertEqual(
            select(
                [4, 5, 6],
                np.zeros(3),
                [1, 2, 3],
                h,
                "diversity",
                {},
                0.1,
                1.0,
                False,
                index,
            ),
            6,
        )

    def test_incremental(self):
        # Tiny deterministic stand-in for the model, exercising cache and EOS handling.
        model = object.__new__(Decoder)
        model.core = False
        model.tok = SimpleNamespace(eos_token_id=3)
        model.args = SimpleNamespace(context=100, strength=1.0)
        model.prompt = lambda _: [100, 101]
        model.decode = lambda _: ""

        def forward(inputs, past):
            i = 0 if past is None else past
            self.assertEqual(inputs, [[100, 101]] if i == 0 else [[i]])
            row = np.full(64, -100.0)
            row[i + 1] = 0.0

            class Tensor:
                def __init__(self, x):
                    self.x = x

                def cpu(self):
                    return self

                def numpy(self):
                    return self.x

                def tolist(self):
                    return self.x.tolist()

                def topk(self, k):
                    return Tensor(self.x), Tensor(np.arange(k))

            return [Tensor(row)], i + 1

        model.forward = forward
        for arm in ARMS:
            self.assertEqual(
                model.generate(
                    "id", "", [[4, 5]], arm, {}, np.random.default_rng(1), 10
                ),
                [1, 2, 3],
            )

    def test_disjoint(self):
        held = [s for _, s in core_jobs(48)]
        self.assertEqual(len(held), 42)
        self.assertTrue(
            set(held).isdisjoint(core_problem(i)[0] for i in range(1000, 1180))
        )

    def test_traces(self):
        graphs = {(seed, i): g for seed, i, g in cases([101, 211, 307], 120)}
        for mode in ("uniform", "qwen", "terms"):
            rows = json.loads((ROOT / mode / "rows.json").read_text())
            stats = json.loads((ROOT / mode / "summary.json").read_text())
            arms = tuple(stats["arms"])
            self.assertEqual(stats["n"], len(rows))
            self.assertEqual(summarize(rows, arms)["arms"], stats["arms"])
            for row in rows:
                for arm in arms:
                    ts = row[arm]
                    self.assertTrue(1 <= len(ts) <= 4)
                    self.assertTrue(ts[-1]["ok"] or len(ts) == 4)
                    self.assertFalse(any(s["ok"] for s in ts[:-1]))
                    if mode == "terms":
                        correct = core_problem(int(row["pid"]))[1]
                        self.assertNotEqual(row["first_body"], correct)
                        self.assertTrue(
                            all(t["ok"] == (t["body"] == correct) for t in ts)
                        )
                    else:
                        edges, facts, _ = graphs[row["seed"], row["graph"]]
                        for t in [{"path": row["initial"], "ok": False}] + ts:
                            node = 0
                            for k, a in enumerate(t["path"]):
                                node = edges[k][node][a]
                            self.assertEqual(node in facts, t["ok"])


if __name__ == "__main__":
    unittest.main()
