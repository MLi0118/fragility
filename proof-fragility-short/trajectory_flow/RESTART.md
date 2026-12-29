# When is a fresh proof better than continuing?

**The denominator changes the answer.** At equal retry count an independent restart has a provable advantage over blindly preserving the same fixed-length prefix of a failed attempt. If the budget counts only newly generated actions, the shorter suffix can buy enough extra attempts to reverse that ranking.

## Proposition for a fixed cut

Fix a theorem, a verifier and a sampling distribution. Let $F$ be the event that a fresh attempt fails, $q=P(F)>0$, and $U$ its prefix of fixed length $j$. Write $f(U)=P(F\mid U)$. Assume the initial draw and subsequent restarts use the same law. A prefix retry samples a fresh suffix independently from that law conditional on $U$. It observes no additional feedback. All $k\ge1$ retries keep the same prefix.

Conditional on initial failure, the chance that **every** prefix retry fails is

$$
P(F_1,\ldots,F_k\mid F_0)
=\frac{E[f(U)^{k+1}]}{q}
\ge \frac{E[f(U)]^{k+1}}{q}
=q^k.
$$

The equality uses conditional independence of the initial suffix and all retries. Jensen's inequality gives the bound. The right side is precisely the chance all independent restarts fail. Equality holds when prefix failure probabilities are constant almost surely. For one retry the restart advantage equals $\operatorname{Var}(f(U))/q$. Observing failure makes prefixes with high failure rates more prevalent.

This averages over failed first draws for each theorem. A specific promising prefix can outperform restart. A cut selected by inspecting the failure, a changed prover, an error-conditioned repair, and cheaper suffixes all fall outside this comparison. The argument also does not rank arbitrary distributions or establish novelty. The fixed prefix can be generalized to a predetermined partition of attempts when retries sample the exact conditional law within the observed cell.

## Controlled experiment

The simulator generates 10,000 development and 10,000 held-out layered implication graphs using seeds 4917 and 4918. Each six-action path selects one of two distinct next nodes per layer, ending at one of six propositions. Two terminal facts are available. Exhaustive enumeration gives all 64 outcomes for each graph. A Lean 4.36.0-rc1 audit checked all 64 paths on the first eight test graphs. All 512 checks agreed, including 194 successes. Larger counts below are numerical enumeration.

At each branch the base policy chooses the second action with probability $p$. The ordering of children is random, so concentration is unrelated to actual proof quality by design. We sample one initial path, retain failures, then integrate retry outcomes exactly. Each row compares policies on the same first failures, but the retained problems differ between rows. The initial attempt is a sunk cost. A second calculation integrates over every possible first failure and checks the proposition for every test graph, five biases and five positive prefix lengths. All 250,000 checks passed to tolerance $10^{-10}$.

| Base p | Test failures | Exact repeat probability | Four restarts | Four uniform retries | Prefix selected at 24 actions | Gain at 24 actions |
|---:|---:|---:|---:|---:|---:|---:|
| .50 | 6,589 | 1.56% | 70.09% | 70.09% | 3 | +11.81 pp |
| .65 | 6,636 | 2.59% | 68.13% | 70.13% | 3 | +10.34 pp |
| .80 | 6,627 | 9.63% | 59.38% | 69.86% | 3 | +7.11 pp |
| .90 | 6,672 | 29.77% | 44.49% | 70.07% | 3 | +4.76 pp |
| .97 | 6,620 | 68.88% | 19.71% | 70.09% | 4 | +2.60 pp |

The development split selected a zero-length prefix in all five four-retry comparisons. At $p=.5$, keeping three actions gave **66.82%** with four retries and **81.91%** with eight retries. Four complete restarts gave **70.09%**. Both eight suffixes and four restarts cost at most 24 new actions. This model charges zero for reusing context and for verification. A real system must also price prefill and verifier calls.

## Experiment with noisy feedback

To isolate the score's effect, assign each complete path a binary score equal to its true outcome with probability $a$, independently flipping it otherwise. Hold the sampled score vector fixed across retries. This intentionally uses the verifier outcome to simulate an imperfect oracle. It does not estimate learnable critic accuracy. The controller assigns mass proportional to $p(X)\exp(t s(X))$. Its seven tested strengths are 0, 0.125, 0.25, 0.5, 1, 2 and 4. Time zero reproduces restart.

For binary scores, let $J_0=E[R]$, $m=E[s]$, and $C=\operatorname{Cov}(R,s)$ under the base policy. The single-draw change is exactly

$$J_t-J_0=\frac{(e^t-1)C}{1+(e^t-1)m}.$$

Thus the sign is fixed for one graph and score vector. Across graphs the denominators and success probabilities vary. Our objective averages $1-(1-J_t)^4$. A score independent of outcomes can still perturb a concentrated policy and alter coverage.

| Score accuracy | p=.50 | p=.65 | p=.80 | p=.90 | p=.97 |
|---|---:|---:|---:|---:|---:|
| .35 | 0 | 0 | 0 | 0 | 0 |
| .50 | 0 | 0 | 0 | +0.99 | +11.03 |
| .55 | +3.74 | +3.36 | +2.70 | +5.24 | +14.88 |
| .65 | +11.82 | +11.57 | +11.44 | +14.33 | +23.50 |
| .80 | +21.34 | +21.68 | +23.62 | +28.66 | +38.82 |
| .95 | +27.16 | +28.63 | +34.73 | +45.80 | +56.08 |

Cells are held-out percentage-point gains against four independent restarts at the strength selected on development. Zero cells selected $t=0$. Other cells selected $t=4$, the upper grid boundary, so we have no estimate of an interior optimum. At $p=.97$, simply switching to uniform sampling gained **50.38 points**, much more than the random critic. A positive gain against a concentrated policy alone does not show that the signal carries useful information.

## Archived Lean Workbook comparison

Five outer folds group by problem ID. Inner folds fit the linear value model and choose a strength without seeing outer test problems. We compare the same seven saved attempts for each of 198 initial failures. Only 24 pools contain any success. The unit is expected solves under four checks. All candidate generation costs have already been spent.

| Selection | Solves | Paired difference from uniform, percentage points |
|---|---:|---:|
| Uniform order without replacement | 19.69 | 0 |
| Greedy max-min diversity | 22.00 | +1.17 [−0.33, +2.67] |
| Repulsive | 20.75 | +0.54 [−0.83, +1.90] |
| Value | 18.05 | −0.83 [−1.82, +0.17] |
| Combined | 20.39 | +0.36 [−0.62, +1.32] |

The paired 95% intervals here use the normal approximation across problems, conditional on the fitted policies. They omit training variability and multiple-comparison adjustments. Previous work used this archive to develop these rules. The score sweep is exploratory. This is a ranking result, separate from independent sampling with replacement in the proposition.

## Reproduction and limits

The new numerical experiments, archived replay and Lean audit completed locally. The [DeepSeek Q8 pilot](remote/README.md) passed and the 198-theorem run launched. Its results are excluded here. The team's existing Phase 4 report on the workstation also finds budget sensitivity when choosing whether to continue an unfinished stream. That is a distinct decision from repairing a completed failure and its results are not pooled here.

See [the test grid](results/regimes/tilts.csv), [prefix curves](results/regimes/prefixes.csv), [integrated bound checks](results/regimes/jensen.json), [policy controls](results/regimes/summary.json) and [Workbook sweep](results/regimes/workbook.csv). All CSV solve columns are proportions except the Workbook solve counts. The pp columns use percentage points.

## Temperature control on 224 Qwen graph failures

The temperature sweep reuses the cached local Qwen logits, the 224 failed initial attempts, and their graph simulator. For each graph it enumerates the 64 possible retries and computes the exact success mass and probability of repeating the initial path. This sweep uses simulation, with every recorded restart outcome checked against the simulator. No model was retrained. The result measures a constrained binary decoder with a strong digit preference.

| Retry temperature | Probability of repeating the initial path | Expected solves within 4 retries |
|---:|---:|---:|
| 1 | 66.64% | 41.18 |
| 1.5 | 45.26% | 79.00 |
| 2 | 30.36% | 102.26 |
| 4 | 10.39% | 133.31 |
| 8 | 4.53% | 143.75 |
| Uniform limit | 1.56% | 149.77 |

The earlier sampled runs gave 43, 113 and 157 for temperatures 1, 2 and the uniform limit. The differences arise from finite random draws. Each row here uses the same problems, which isolates the effect of temperature on the retry policy. These results support a temperature control whenever the base model repeats itself. They do not show that sampling uniformly helps an unconstrained mathematical language model. See [the complete curve](results/regimes/temperature.csv).
