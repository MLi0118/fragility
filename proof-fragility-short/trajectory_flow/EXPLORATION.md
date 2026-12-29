# Does diversity help proof search?

Max-min diversity is the strongest candidate for a fresh Workbook test. Its first-check distance from the failed proof increased by 40% and it found 22 of the 24 available solves within four checks. The uncertainty still includes no improvement over random ordering.

## Same seven candidates, different verification orders

Cells show expected numbers of solved problems after 1, 2 or 4 checks, excluding the shared initial failure. The three flow rows evolve selection probabilities. A second experiment below moves proof features directly.

| Policy | Workbook 1 | 2 | 4 | Synthetic Lean 1 | 2 | 4 |
|---|---:|---:|---:|---:|---:|---:|
| Independent restart | 7.57 | 13.05 | 19.69 | 138.14 | 226.48 | 327.86 |
| Max-min diversity | 11 | 15 | 22 | 172 | 278 | 354 |
| Repulsive flow | 8.64 | 14.85 | 20.91 | 158.29 | 257.72 | 350.87 |
| Value-guided flow | 7.67 | 12.79 | 18.53 | 210.44 | 303.95 | 374.64 |
| Combined flow | 8.12 | 13.85 | 20.27 | 188.62 | 285.15 | 364.42 |

**Workbook.** Of 198 first failures, 174 had no successful alternative in the saved pool. Max-min improved the four-check solve rate by 1.17 percentage points (paired 95% bootstrap interval −0.36 to +2.61). Repulsion improved it by 0.62 points (−0.10 to +1.36). The method was motivated by these same data, so this is exploratory. Rotating through every failed start and averaging within each of 222 theorems gave 45.78 max-min solves against 43.63 random and 44.76 repulsive. This reuses the data. Neither test establishes a generation or token advantage. No new DeepSeek proofs were sampled.

**Synthetic Lean.** The 479 original failures received seven random follow-up scripts each. Of these problems 391 had at least one success in the pool. Lean 4.36.0-rc1 checked all 3,635 unique problem/script pairs including initial failures. Duplicate candidates retain their probability mass. Value guidance gained 9.77 percentage points over independent restart at four checks (8.46 to 11.09). The penultimate action has an informative two-step lookahead feature. The terminal score and sibling contrast are masked to prevent seeing the outcome. This local signal is unavailable in the syntax-only Workbook representation. Earlier experiments generated paths dynamically, so their raw counts are not directly comparable.

## Direct transport of trajectory features

In a follow-up, each remaining candidate starts as an equally weighted particle. We evolve it for 12 Euler steps of size 1/6, then decode to the nearest remaining candidate. Repulsion follows the negative gradient of mean Gaussian similarity to failures. Attraction follows the gradient of a Gaussian-weighted average of standardized predicted values. The combined field averages both. Classical multidimensional scaling preserves the eight pairwise Euclidean point locations up to isometry and floating point error.

| Four checks | Workbook | Synthetic Lean |
|---|---:|---:|
| Independent restart | 19.69 | 327.86 |
| Max-min diversity | 22 | 354 |
| Repulsive flow | 19.59 | 327.86 |
| Value-guided flow | 18.66 | 378.15 |
| Combined flow | 19.71 | 330.07 |

The direct repulsion variant changed first-choice Workbook distance from 1.021 to 1.029. Moving away from a failure can leave the nearest decoded candidate unchanged. Probability repulsion increased distance to 1.266 and max-min to 1.434. These distances measure syntax and tactic features, not mathematical strategy.

## Implementation and audit

- Independent restart uniformly orders the seven independent draws without replacement. At every budget the script checks the exact hypergeometric probability against the enumerated result. Max-min maximizes minimum Euclidean distance to all failures so far, breaking ties by original order.
- Divide distances by median within-pool pairwise distance, including the initial failure. Use 1 for degenerate scales. Repulsion scores are negative mean Gaussian similarities to failed candidates. Value is a ridge predictor fitted on five folds grouped by theorem ID for Workbook, or 180 separate training graphs per seed for Lean.
- Standardize each score over remaining candidates. Combined guidance averages standardized scores. Starting from uniform probabilities, integrate the replicator equation dq_i/dt = q_i(s_i − sum_j q_j s_j) exactly at time 1. Its solution is softmax(s). Thus this implementation is also a simple weighted sampler. It does not establish an advantage from ODE integration over ordinary reranking. Half and double strength are included in the summaries.
- After each failure update scores. Exact dynamic programming sums probability mass over failed subsets and stops on success. Outcomes never enter candidate scoring. All policies pay for the full pool and use equal verification budgets. The pooled results are conditional expectations, so counts can be fractional.
- Summary and per-problem score arrays contain expected solves at 1, 2, 4 and mean normalized distance of the first choice from the failure. Paired intervals use 10,000 problem bootstrap resamples conditional on the fitted models and pools, without multiple-comparison correction.

From proof-fragility-short, using Python 3.12, NumPy and the same Lean toolchain as the original benchmark, run

```sh
python trajectory_flow/explore.py workbook data rerun/exploration
python trajectory_flow/explore.py lean scratch/exploration rerun/exploration
```

Raw outcomes, policies and summaries are in results/exploration. The synthetic random stream uses the archived graph indices and cut lengths in results/lean_SEED.json.
