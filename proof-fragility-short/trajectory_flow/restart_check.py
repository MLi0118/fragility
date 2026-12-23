"""Enumerate prefixes to check the conditional Jensen bound and its limits."""

import argparse
import functools
import json
import operator
from pathlib import Path

import numpy as np
from regimes import BIASES, DEPTH, PATHS, worlds


def exact(y, p, k=4):
    # Pseudocode: group all 64 leaves by their first j actions.
    # Weight each group's failure rate raised to k+1 by its prefix probability.
    # Divide by first-attempt failure probability to condition on an observed failure.
    weights = np.prod(np.where(PATHS, p, 1 - p), axis=1)
    fail = (~y) * weights
    q = fail.sum(1)
    valid = q > 1e-10
    q = q[valid]
    restart = 1 - q**k
    rows = []
    for j in range(DEPTH):
        mass = weights.reshape(2**j, -1).sum(-1)
        fj = fail[valid].reshape(len(q), 2**j, -1).sum(-1) / mass

        def rate(b, fj=fj, mass=mass, q=q):
            return 1 - (mass * fj ** (b + 1)).sum(1) / q

        fixed = rate(k)
        budget = rate(k * DEPTH // (DEPTH - j))
        gap = restart - fixed
        assert gap.min() > -1e-10
        if j == 0:
            assert np.max(abs(gap)) < 1e-10
        rows.append(
            {
                "p": p,
                "kept": j,
                "eligible": len(q),
                "min_gap": float(gap.min()),
                "fixed_gain_pp": float(-100 * np.average(gap, weights=q)),
                "equal_action_gain_pp": float(
                    100 * np.average(budget - restart, weights=q)
                ),
            }
        )
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    a = parser.parse_args()
    y = worlds(4918, 10000)[0]
    rows = functools.reduce(operator.iadd, (exact(y, p) for p in BIASES), [])
    a.out.mkdir(exist_ok=True, parents=True)
    (a.out / "jensen.json").write_text(json.dumps(rows, indent=2))
    print(
        sum(r["eligible"] for r in rows if r["kept"]), "nontrivial prefix comparisons"
    )
