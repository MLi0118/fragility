"""Whole-trajectory conditional rectified flow. Only dependency: NumPy."""

import numpy as np


class Transport:
    def __init__(self, failed, target, context, seed=13, width=128, repeats=6):
        rng = np.random.default_rng(seed)
        x, y, c = map(np.asarray, (failed, target, context))
        assert len(x) == len(c) and x.shape == y.shape and len(x) > 0
        self.shape = x.shape[1:]
        x, y = x.reshape(len(x), -1), y.reshape(len(y), -1)
        self.mu = x.mean(0)
        self.std = np.maximum(x.std(0), 0.25)
        x, y = (x - self.mu) / self.std, (y - self.mu) / self.std
        self.delta = (y - x).mean(0)
        self.W = rng.normal(size=(2 * x.shape[1] + c.shape[1] + 1, width)) / np.sqrt(
            x.shape[1]
        )
        self.b = rng.normal(size=width) * 0.4
        # Linear skip and nonlinear random features, with ridge-regularized output.
        i = np.repeat(np.arange(len(x)), repeats)
        t = rng.uniform(size=(len(i), 1))
        start = x[i] + 0.25 * rng.normal(size=x[i].shape)
        v = y[i] - start
        a = self.features(start + t * v, x[i], c[i], t)
        self.beta = np.linalg.solve(
            a.T @ a + len(i) * 0.04 * np.eye(a.shape[1]), a.T @ (v - self.delta)
        )

    def features(self, z, x, c, t):
        a = np.column_stack((z, x, c, 2 * t - 1))
        return np.column_stack((a, np.tanh(a @ self.W + self.b)))

    def predict(self, failed, context, steps=12, noise=0):
        x = (np.asarray(failed).reshape(-1, self.mu.size) - self.mu) / self.std
        z = x + 0.25 * noise
        for k in range(steps):
            a = self.features(z, x, context, np.full((len(x), 1), k / steps))
            z = z + (self.delta + a @ self.beta) / steps
        return (z * self.std + self.mu).reshape((-1,) + self.shape)
