"""Independently check a slice of the numerical simulator with the Lean kernel."""

import argparse
from pathlib import Path

import numpy as np
from lean_test import lean, verify
from regimes import DEPTH, PATHS, worlds


def audit(out, n=8):
    rng = np.random.default_rng(4918)
    # Consume the full test split in the same order as the simulator.
    edges = rng.random((10000, DEPTH, 6, 6)).argsort(-1)[..., :2]
    facts = rng.random((10000, 6)).argsort(-1)[:, :2]
    y = worlds(4918, 10000)[0]
    tasks = []
    for i in range(n):
        graph = edges[i], set(facts[i]), None
        tasks.extend((lean(graph, path), bool(ok)) for path, ok in zip(PATHS, y[i]))
    verify(tasks, out, "leanprover/lean4:v4.36.0-rc1")
    print(len(tasks), "Lean verdicts matched;", sum(ok for _, ok in tasks), "accepted")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("scratch", type=Path)
    audit(p.parse_args().scratch)
