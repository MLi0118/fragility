"""Generation-time steering, independent of the underlying prover."""

import numpy as np

ARMS = ("restart", "diversity", "repulsive", "value", "combined")


def steer(base, penalty, value, arm, strength=1.0):
    """Log probability at t=1 of the replicator ODE; base may be unnormalized."""
    if arm == "restart":
        return base
    if arm == "diversity":
        return np.where(penalty <= penalty.min() + 1e-10, base, -np.inf)
    repel = -penalty
    score = {"repulsive": repel, "value": value, "combined": 0.5 * (repel + value)}[arm]
    return base + strength * score


def draw(logits, u):
    p = np.exp(logits - np.max(logits))
    return min(len(p) - 1, int(np.searchsorted(p.cumsum(), u * p.sum(), side="right")))


def repetition(prefix, history, n, window=3, hard=False):
    """Penalize next actions seen after the same recent context in a failed attempt."""
    cost = np.zeros(n)
    width = min(len(prefix), window)
    for failed in history:
        if len(failed) <= len(prefix):
            continue
        prev = failed[len(prefix) - width : len(prefix)]
        mismatch = sum(a != b for a, b in zip(prev, prefix[-width:])) if width else 0
        if not hard or not mismatch:
            cost[failed[len(prefix)]] += np.exp(-mismatch)
    return cost / (len(history) or 1)


def summarize(rows, arms=ARMS):
    idx = np.random.default_rng(190).integers(len(rows), size=(10000, len(rows)))
    result = {"n": len(rows), "arms": {}}
    for a in arms:
        s = np.array(
            [[any(t["ok"] for t in r[a][:k]) for k in [1, 2, 4]] for r in rows], float
        )
        if a == "restart":
            ref = s
        d = (s - ref)[:, -1]
        tokens = sum(t["cost"] for r in rows for t in r[a])
        duplicates = 0
        for r in rows:
            seen = {tuple(r["initial"])}
            for t in r[a]:
                p = tuple(t["path"])
                duplicates += int(p in seen)
                seen.add(p)
        attempts = sum(len(r[a]) for r in rows)
        result["arms"][a] = {
            "solves": s.sum(0).astype(int).tolist(),
            "delta_pp": [
                100 * d.mean(),
                *np.quantile(d[idx].mean(1) * 100, [0.025, 0.975]),
            ],
            "attempts": attempts,
            "duplicates": duplicates,
            "cost": tokens,
            "cost_per_solve": tokens / s[:, -1].sum() if s[:, -1].sum() else None,
        }
    return result
