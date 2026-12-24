# Does the flow improve history-conditioned restart?

The direct predictor is the simpler choice here. It matched or exceeded the flow on both four-retry tests. Neither learned approach showed a clear advantage over random ordering on Lean Workbook.

## Fresh Lean proofs

Each cell counts solved problems out of the same 479 initial failures as the previous synthetic study. Budgets count retries after that shared failure. Each restart starts at the theorem.

| Method | 1 retry | 2 retries | 4 retries |
|---|---:|---:|---:|
| Independent random restart | 139 | 233 | 340 |
| History, direct prediction | 376 | 422 | 452 |
| History, conditional flow | 341 | 409 | 442 |
| Latest failure only, direct | 376 | 427 | 447 |
| Latest failure only, flow | 341 | 408 | 439 |
| Local lookahead, randomized ties | 387 | 429 | 452 |

The flow beat random restart by 21.29 percentage points at four retries (paired 95% bootstrap interval +17.33 to +25.26). Against direct prediction the difference was −2.09 points (−4.59 to +0.21). At one retry the direct model led by 7.31 points (2.92 to 11.48). Using earlier failures added 3 solves for flow and 5 for direct at four retries, with both intervals crossing zero. The latest-only control masks history at inference using the same trained model.

Lean 4.36.0-rc1 checked 3,349 distinct scripts, including initial failures. Every check agreed with the graph simulator used for feedback. Duplicate paths still consume attempts. The two learned decoders and lookahead see local evidence of reachable terminal facts. Random restart ignores it. Lookahead alone tied the direct model at four retries, so these results do not isolate a benefit from learning. The synthetic problem is limited to six applications and a final assumption.

## Lean Workbook replay

Each cell is the mean number solved out of 198 initially failed theorems over three model seeds and ten rollout draws per seed. All methods use the same seven previously generated candidates per theorem. They reveal stored verification outcomes one at a time without replacement and stop on success. This measures ranking under a verification budget. Fresh DeepSeek generation and token savings remain untested.

| Method | 1 check | 2 checks | 4 checks |
|---|---:|---:|---:|
| Random ordering, sampled | 7.87 | 13.47 | 20.07 |
| Random ordering, exact expectation | 7.57 | 13.05 | 19.69 |
| History, direct prediction | 4.30 | 10.83 | 20.03 |
| History, conditional flow | 5.13 | 10.87 | 19.57 |
| Latest failure only, direct | 4.30 | 10.73 | 19.97 |
| Latest failure only, flow | 5.13 | 10.90 | 19.70 |

At four checks the flow trailed direct prediction by 0.24 percentage points (−0.76 to +0.30). Only 24 pools contain any successful candidate. The exact uniform expectation comes from the original replay in results/summary.json.

## Design and reproduction

History comprises the latest failed trajectory, the elementwise mean of all failures including the latest, and the count divided by four. Workbook adds theorem features. The archives lack compiler feedback, so the models observe failure and trajectory features only. Successful attempts end the rollout. Each method updates its own history.

Both networks use identical sampled training histories and targets, 128 shared random nonlinear features plus linear terms, ridge regression, the same Gaussian draws and nearest-feature decoding. The conditional flow learns velocity along noise-to-success interpolations and integrates with 12 Euler steps. Direct regression predicts a successful endpoint from history and noise in one evaluation. Its independent noise can be averaged away by squared loss. Equal retry budgets allow different inference costs. This compares two practical models, not every possible non-flow sampler.

Training samples 12 histories per mixed-outcome training problem. Workbook uses five folds grouped by problem ID and 10-position syntax trajectories. Synthetic training uses 180 separate graphs per seed and six-position action and lookahead trajectories. Seeds are 13, 31 and 71. Summary arrays report paired percentage-point differences and percentile bounds from 10,000 bootstrap resamples of problems after averaging within each problem. Intervals condition on the fitted models and are unadjusted for multiple comparisons.

From proof-fragility-short with NumPy and the original Lean toolchain installed, run

```sh
python trajectory_flow/history.py lean scratch/history rerun/history
python trajectory_flow/history.py workbook data rerun/history
```

The synthetic test uses the existing results/lean_SEED.json files to reconstruct the previous random stream. The new raw traces and summaries are under results/history. Workbook indices refer to zero-based positions in the original harvest, with index 0 reserved for the initial failure.
