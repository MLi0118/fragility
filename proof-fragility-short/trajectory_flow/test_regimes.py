"""Small invariants for the educational restart experiments."""

import unittest

import numpy as np
from regimes import PATHS, TIMES, condition, prefix, solve, tilt, worlds
from restart_check import exact


class RestartChecks(unittest.TestCase):
    def test_fixed_prefix_bound(self):
        for p in (0.5, 0.97):
            rows = exact(worlds(555, 250)[0], p)
            self.assertTrue(all(r["min_gap"] >= -1e-10 for r in rows))

    def test_binary_flow_matches_direct_enumeration(self):
        y, _, u, base = condition(worlds(19, 80), 0.8)
        score = u < 0.5
        got, _ = tilt(y, base, score)
        for i, t in enumerate(TIMES):
            mass = base * np.exp(t * score)
            np.testing.assert_allclose(
                got[i], solve((mass * y).sum(1) / mass.sum(1)), atol=1e-12
            )

    def test_budget_reversal_possible(self):
        # Success depends only on the final bit. A prefix has no predictive value.
        y = PATHS[:, -1].astype(bool)[None, :]
        fixed, budget = prefix(y, PATHS[:1], np.ones(64) / 64)
        self.assertEqual(fixed[0, 0], fixed[3, 0])
        self.assertGreater(budget[3, 0], budget[0, 0])

    def test_no_positive_path(self):
        y = np.zeros((1, 64), bool)
        q, _ = tilt(y, np.ones(64) / 64, ~y)
        self.assertFalse(q.any())


if __name__ == "__main__":
    unittest.main()
