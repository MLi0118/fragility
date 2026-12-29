# Why does restart work in proof search?

**Start with [the new study and proof](RESTART.md).** Keeping a fixed prefix after failure can only hurt or tie independent restart under the same conditional sampler and number of tries, averaged over failed starts. When a preserved prefix buys more retries the conclusion can reverse. This is a restricted result, and an adaptive repair policy can outperform restart.

## Reading guide

| Question | Code or explanation |
|---|---|
| What does the bound assume? | [Jensen proof and experiments](RESTART.md) · [numerical checks](restart_check.py) |
| How do concentration, feedback and budget interact? | [Grid experiment with pseudocode](regimes.py) |
| Does the simulator agree with Lean? | [Exhaustive audit of eight graphs](check_worlds.py) |
| How does tuning work on saved proofs? | [Nested folds](real_sweep.py) · [exact search](explore.py) |
| What happened with actual generated attempts? | [Toy tests](TOY.md) · [online pipeline](RUN.md) |
| How do the different flows work? | [Methods](RESTART.md) · [history](HISTORY.md) · [diversity](EXPLORATION.md) |

## Algorithm in plain language

```text
For each base policy, draw a first attempt and keep the failures.
For every prefix length and feedback strength:
    Sum the probabilities of all successful leaves under the new policy.
    Convert one-try success to cumulative success for the allowed retries.
Select settings on development graphs, then freeze them.
On test graphs compare each intervention with a restart on the same failure.
Repeat with equal newly generated actions instead of equal retry counts.
```

A concrete example is a six-action proof with a three-action prefix. Four fresh proofs can cost 24 actions. For that same allowance we can generate eight suffixes. Equal retries and equal action cost answer different questions.

## Reproduce the new results

Use Python 3.12 and NumPy. From the trajectory_flow directory run

```sh
python -B regimes.py rerun/regimes
python -B restart_check.py rerun/regimes
python -B temperature.py rerun/regimes
python -B real_sweep.py ../data rerun/regimes
python -B check_worlds.py scratch/regimes
python -B -m unittest discover
```

The replay uses the repository harvest files. Only the graph audit needs Lean 4.36.0-rc1. The grid and exact bound check require no GPU. [Run instructions](RUN.md) cover prior online experiments. The [workstation adapter](remote/README.md) passed a 12-attempt pilot and started the full DeepSeek Q8 study. Results from that ongoing run are separate from the replay below.

## Earlier paired transport experiments

## Lean Workbook replay

Source commit 29ab393, ds_harvest.json and ds_harvest2.json. Of 260 theorems with eight attempts each, 198 failed on attempt one. Only 24 of these had any success in the other seven. We used the stored verification flags. Each row below spends the same seven precomputed generations per theorem and checks the highest ranked k. Uniform ordering uses the exact without-replacement expectation. These are solve counts across 198 theorems. This design cannot establish a generation or token advantage.

| Ranking | k=1 | k=2 | k=4 | k=7 |
|---|---:|---:|---:|---:|
| Uniform restart order | 7.57 | 13.05 | 19.69 | 24 |
| Recorded order | 7 | 10 | 20 | 24 |
| Shortest | 10 | 17 | 19 | 24 |
| Closest to failure | 4 | 7 | 19 | 24 |
| Closest to flow endpoint | 4 | 9 | 20 | 24 |
| Single Euler step | 2 | 9 | 21 | 24 |
| Direction alignment* | 10 | 16 | 23 | 24 |
| Linear success predictor* | 11 | 14 | 18 | 24 |

*Added after inspecting the first replay. The summary JSON gives [solve count, lower, upper] using a paired theorem bootstrap (10,000 draws) for percentage-point differences against uniform order. Intervals condition on the fitted models and pools and omit multiple-testing correction. At four checks the endpoint difference is +0.16 points (95% interval −1.67 to +1.86). The exploratory direction result is +1.67 points (+0.48 to +2.97).

**Sensitivity.** Repeating for every failed starting attempt and averaging within each of 222 theorems with failures, direction scored 27.33, 36.19 and 44.14 expected solves at one, two and four checks. Uniform ordering scored 27.29, 35.71 and 43.63. This changes the theorem mix and reuses the same data. It is not an independent replication. The sensitivity JSON uses [uniform, shortest, direction].

**Localization.** On the 209 existing labels the peak displacement matched 25 cuts, versus 35 for always choosing the last line and 21.09 expected at random. The labels depend on a successful restart gate and adaptive suffix probes. We use them only for localization.

## What the model learns

Five folds split by SHA-256 of problem ID. Each training theorem contributes all failed/successful pairs, so only mixed-outcome theorems supply transport supervision. A 10-position interpolation of syntax, indentation, length and tactic features represents each proof. This loses semantic state and exact line alignment. A random-feature network with a ridge-fitted output learns velocity along straight paths from jittered failed trajectories to successful ones, conditioned on the original failure and theorem features. Twelve Euler steps evolve the whole array from the unperturbed failure. A separate proof-progress coordinate locates peak smoothed squared displacement and snaps it to a line. This heuristic can identify a downstream symptom. Direction ranking projects the normalized candidate change onto the predicted change. There is no learned Lean state encoder or free-form tactic generator here.

## Fresh Lean core test

Seeds 13, 31 and 71 produced 720 random six-step implication graphs, 479 initial failures and 3,353 Lean checks including initial attempts. Each repair gets one six-application script ending with assumption. Training uses separate graphs and exact simulated reachability along sampled paths. The test checks every emitted script against Lean 4.36.0-rc1 and requires agreement with the simulator. Some graphs may have no solution. Local two-step lookahead features include direct visibility of terminal facts. This deliberately simple setting is easier than Workbook.

| Repair | Solved / 479 |
|---|---:|
| Random restart | 139 |
| Random cut, random continuation | 143 |
| Flow cut, random continuation | 99 |
| Flow cut, guided continuation | 208 |
| Guided restart | 370 |
| Greedy lookahead from start | 376 |

Guided decoding selects the available action whose local features best match the transported target at each step. In 450 cases the cut kept five of six actions. The stronger restart controls show why beating random search alone is insufficient.

## Reproduce

From proof-fragility-short with Python 3.12, NumPy 2.5.5 and the indicated Lean toolchain installed, run

```sh
python trajectory_flow/workbook.py data rerun
python trajectory_flow/sensitivity.py data rerun
for s in 13 31 71; do
  python trajectory_flow/lean_test.py rerun scratch/$s --seed $s
done
```

## Fresh Workbook evaluation pending

Only the planning path was tested locally (198 jobs, 166 nonzero proposed cuts). The live path requires the project's configured optimizing-lean-agents checkout, Lean REPL, Mathlib, vLLM, DeepSeek-Prover-V2-7B and compatible GPU. Run from that checkout with SHORT set to the absolute path of proof-fragility-short.

```sh
python "$SHORT/trajectory_flow/live.py" "$SHORT/data" "$SHORT/src" live13.jsonl --seed 13
```

Compare fresh restart, random cut and flow cut with four continuations per arm. Equal cuts reuse samples. Oversize prefixes fall back to restart. The runner reports raw and reranked results with all generated tokens charged, using equal sample caps rather than equal realized tokens. Ranking can affect the first verification only when comparing top-1 and top-K. All candidates are verified for evaluation. Repeat on unseen theorems before making a deployment decision.
