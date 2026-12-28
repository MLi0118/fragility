"""Upper certificates for binary retry audits, no model or data dependencies.

Give population moments as Fractions or strings. For finite-sample evidence pass
simultaneously valid moment intervals, never point estimates. A genuinely
incompatible input has no statistical interpretation. See SPARSE_MOMENT_CERTIFICATES.md.
"""
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations_with_replacement, product
from math import perm

# '31' denotes E[mu_3 Q], '22' denotes E[mu_2 ** 2], etc.
DESIGNS = {
    "three": ("1", "11", "2", "21"),
    "staged": ("1", "11", "21", "31"),
    "four": ("1", "11", "2", "21", "3", "31"),
    "all3": ("1", "11", "2", "111", "21", "3"),
    "all4": ("1", "11", "2", "111", "21", "3", "1111", "211", "31", "22", "4"),
}


def _compositions(n, size):
    if size == 1:
        yield (n,)
    else:
        for i in range(n + 1):
            for tail in _compositions(n - i, size - 1):
                yield (i,) + tail


def _terms(shape, size):
    """Expand product of power sums into monomials of weights and atoms."""
    terms = Counter()
    for labels in product(range(size), repeat=len(shape)):
        powers = [0] * size
        for j, exponent in zip(labels, shape):
            powers[j] += int(exponent)
        terms[(tuple(labels.count(j) for j in range(size)), tuple(powers))] += 1
    return terms


def bernstein_rows(keys, n):
    """Yield integer rows (constant, moments..., gain), all scaled by constant."""
    size = 3 if "22" in keys else 2
    d = max(3, max(sum(map(int, s)) for s in keys))
    if n < d:
        raise ValueError("Bernstein degree must be at least " + str(d))
    scale = perm(n, d) ** (size + 1)
    terms = [_terms(key, size) for key in keys]

    @lru_cache(None)
    def denom(a, b):
        return scale // (perm(n, sum(a)) * _prod(perm(n, j) for j in b))

    falling = [[perm(i, j) for j in range(d+1)] for i in range(n+1)]
    # Permuting atoms and their weights together does not change a row.
    for weights in _compositions(n, size):
        for atoms in combinations_with_replacement(range(n + 1), size):
            def coeff(a, b):
                v = denom(a, b)
                for j in range(size):
                    v *= falling[weights[j]][a[j]] * falling[atoms[j]][b[j]]
                return v

            moments = [sum(mult * coeff(a, b) for (a, b), mult in ts.items())
                       for ts in terms]
            # g is a max over subsets of sum_i p_i (x_i q - x_i^3).
            # At each coefficient the maximizing subset takes positive terms.
            gain = 0
            for i in range(size):
                unit = tuple(int(i == j) for j in range(size))
                value = -coeff(unit, tuple(3 * x for x in unit))
                for k in range(size):
                    a = tuple(unit[j] + int(j == k) for j in range(size))
                    value += coeff(a, a)
                gain += max(0, value)
            yield (scale, *moments, gain)


def _prod(xs):
    result = 1
    for x in xs:
        result *= x
    return result


def upper_bound(bounds, degree=8, precision=10**8):
    """Return a rational upper bound, intercept and slopes for a moment box.

    SciPy suggests slopes only. The entire final inequality is checked in
    integer arithmetic. Higher degree may require substantially more RAM.
    """
    import numpy as np
    from scipy.optimize import linprog

    keys = tuple(bounds)
    if not keys or not set(keys).issubset(DESIGNS["all4"]):
        raise ValueError("Use a nonempty subset of the all4 shape keys")
    if not isinstance(precision, int) or precision <= 0:
        raise ValueError("precision must be a positive integer")
    intervals = [tuple(map(F, v)) if isinstance(v, (list, tuple)) else (F(v), F(v))
                 for v in bounds.values()]
    if any(not (0 <= lo <= hi <= 1) for lo, hi in intervals):
        raise ValueError("Invalid moment interval")
    rows = list(bernstein_rows(keys, degree))
    scale = rows[0][0]
    matrix = np.asarray(rows, dtype=float) / scale
    # Intercept plus difference of positive/negative slope components.
    obj = [1.] + [float(hi) for _, hi in intervals] + [-float(lo) for lo, _ in intervals]
    lhs = np.column_stack((-matrix[:, :-1], matrix[:, 1:-1]))
    result = linprog(obj, A_ub=lhs, b_ub=-matrix[:, -1],
                     bounds=[(None, None)] + [(0, None)] * (2 * len(keys)), method="highs")
    if not result.success:
        raise ValueError("LP failed. Check moment feasibility. " + result.message)
    slopes = [round(float(a-b) * precision)
              for a,b in zip(result.x[1:1+len(keys)], result.x[1+len(keys):])]
    residual = max(row[-1] * precision - sum(s*x for s,x in zip(slopes, row[1:-1]))
                   for row in rows)
    intercept = F(residual, scale * precision)
    coeffs = {key: F(s, precision) for key,s in zip(keys, slopes)}
    value = intercept + sum(s*(hi if s >= 0 else lo)
                            for s,(lo,hi) in zip(coeffs.values(), intervals))
    if value < 0:
        raise ValueError("Impossible moment box")
    return value, intercept, coeffs
