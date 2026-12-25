from concurrent.futures import ThreadPoolExecutor
import unittest

from verifier import Pool

HEADER = "import Mathlib\nopen Nat\ntheorem demo\n    (n : ℕ) : n = n := by"


class VerificationTests(unittest.TestCase):
    def test_guard(self):
        with Pool() as pool:
            for tactic in ("sorry", "admit", "native_decide", "sorryAx", "rfl\n#check Nat"):
                self.assertTrue(pool.check(HEADER, "  " + tactic)["rejected"])

    def test_reuse_and_coordinates(self):
        with Pool() as pool:
            self.assertTrue(pool.check(HEADER, "  rfl")["ok"])
            pid = pool.workers[0].process.pid
            bad = pool.check(HEADER, "  -- plan\n  have h : True := trivial\n\n  exact h")
            self.assertFalse(bad["ok"])
            self.assertEqual(bad["error_step"], 2)
            self.assertTrue(pool.check(HEADER, "  rfl")["ok"])
            self.assertEqual(pid, pool.workers[0].process.pid)

    def test_concurrent(self):
        with Pool(2) as pool, ThreadPoolExecutor(2) as executor:
            results = executor.map(lambda body: pool.check(HEADER, body)["ok"],
                                   ["  rfl", "  exact True.intro"] * 2)
            self.assertEqual(list(results), [True, False] * 2)

    def test_timeout(self):
        with Pool() as pool:
            with self.assertRaises((RuntimeError, BrokenPipeError)):
                pool.check(HEADER, "  rfl", timeout=0)
            self.assertIsNone(pool.workers[0].process)
            self.assertTrue(pool.check(HEADER, "  rfl")["ok"])
