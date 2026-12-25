"""Fixed development folds. Targets and descendants always inherit the same group."""

from dataset import problems, ROOT
from collect_attempts import pin


def groups():
    # The validation order is a fixed hash permutation independent of all outcomes.
    return {r["problem_id"]: i % 5 for i,r in enumerate(problems())}


def partition(rows, held_out):
    if held_out not in range(5):
        raise ValueError("Bad fold")
    index = groups()
    fit, evaluate = [], []
    for r in rows:
        if r["split"] != "valid" or r["problem_id"] not in index:
            raise ValueError("Unknown or held-out benchmark data")
        (evaluate if index[r["problem_id"]] == held_out else fit).append(r)
    return fit, evaluate


if __name__ == "__main__":
    pin(ROOT/"data/folds.json", groups())
