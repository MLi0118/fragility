# Toy results · When does diversity help?

**It helped most when the base policy kept repeating the same path.** On the uniform graph policy, eliminating exact repeats did little. On constrained Qwen, even switching to uniform actions recovered most of the improvement.

## Fresh Lean runs

Each entry counts additional goals solved in at most four retries after a shared first failure within a column. The columns have different denominators.

| Restart policy | Uniform graph / 250 | Qwen graph / 224 | Qwen proof terms / 35 |
|---|---:|---:|---:|
| Independent | 170 | 43 | 11 |
| Hard diversity | 166 | **165** | **24** |
| Repulsive flow | 169 | 78 | 13 |
| Value-guided flow | **206** | 69 | 14 |
| Combined flow | 187 | 68 | 14 |
| Double temperature | 170 | 113 | — |
| Uniform actions | 170 | 157 | — |
| Exclude exact failed paths | 174 | 132 | — |

- **Graphs.** Six binary decisions per proof. The two policies started on the same 360 graphs. Uniform solved 110 immediately and Qwen solved 136. On retries Qwen repeated an earlier path 630/806 times, versus 21/690 for uniform. Qwen preferred digit 1 on all 14 local prompts. Hard diversity yielded zero repeated paths here. Its lead over switching to uniform actions was 8/224, with a paired bootstrap interval of −3.13 to +10.71 percentage points.
- **Proof terms.** Qwen chose a function and an argument from four options each. We excluded five training overlaps and one duplicate from 48 instances. Seven of 42 remaining goals succeeded initially. Hard diversity recovered 24/35 versus 11/35 for restart. This small grammar makes avoiding a previously chosen function unusually powerful.
- **Verification.** Lean checked 1,868 distinct uniform graph scripts and 2,282 Qwen graph scripts within their respective runs. A separate audit rechecked all 601 retained proof-term attempts, including initial attempts and duplicates. These counts overlap across runs. The graph policy uses cached local logits and the proof-term policy uses constrained decoding. Neither is free-form Lean Workbook generation.

## Earlier toy tests

With stronger lookahead, guided suffix repair solved 208/479 versus 139 for random restart, 370 for guided restart and 376 for greedy lookahead. At four retries, history-conditioned direct prediction solved 452/479 versus 442 for learned flow. The newer experiments hide final-action outcome features and use fresh graphs. See [history](HISTORY.md), [pool experiments](EXPLORATION.md), and [run instructions](RUN.md).
