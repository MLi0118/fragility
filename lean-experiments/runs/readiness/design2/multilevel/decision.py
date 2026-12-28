"""Choose an audit action from a frozen table. Run after the complete coarse survey."""
from pathlib import Path
from verify import check, F, fractions
import json
import argparse

def action(plan, survivors, unknown, ticket):
    if not 0 <= unknown <= survivors <= plan['n'] or not 0 <= ticket < 10**8:
        raise ValueError("Invalid counts or ticket")
    def lookup(s):
        end = 0
        for _, m, c, p in plan['rule'].get(str(s), []):
            end += int(p * 10**8)
            if ticket < end:
                return m, c
        return None
    choices = [lookup(s) for s in range(survivors - unknown, survivors + 1)]
    if None in choices:
        return None
    limit = min(m for m, c in choices)
    m = max(survivors*f//1000 for f in fractions if survivors*f//1000 <= limit)
    c = max(c for m0, c in choices)
    return None if c > m else (m, c)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan', type=Path)
    parser.add_argument('survivors', type=int, help='include unknowns in survivor count')
    parser.add_argument('ticket', type=int, help='one independent uniform integer in [0, 100000000)')
    parser.add_argument('--unknown', type=int, default=0, help='unresolved screens')
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError('Validation requires Python assertions enabled')
    plan = json.loads(args.plan.read_text(), parse_float=F)
    check(plan)
    a = action(plan, args.survivors, args.unknown, args.ticket)
    print("Inconclusive" if a is None else f"Audit first {a[0]} survivors and require {a[1]} confirmed clearances within budget")
