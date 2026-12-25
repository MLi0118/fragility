# Phase 4 · How much is an unfinished proof worth?

**Decision.** Drop the claim that continuing a proof rarely helps in general. The remaining token budget changed the answer sharply for both provers. A narrower finding survived. At our original decision point, a simple fixed rule captured nearly all of the performance obtainable by picking the successful action in hindsight. The learned rule did not demonstrate a meaningful advantage. This study alone is a weak case for an ICML main-track submission.

## What we tested

The [locked local protocol](runs/phase4/protocol.json) used the same 240 new statements for both Goedel-Prover-V2-8B and DeepSeek-Prover-V2-7B. We selected 120 validation theorems from [miniF2F](data/README.md) outside the original 30, and 120 from fold 2 of the screened [Lean-Workbook pool](PHASE3A.md). Selection was by salted hash with checks for identifier and normalized template collisions. The final miniF2F test split stayed sealed. Treat the current cohort as development data going forward. The screen cannot eliminate semantic duplicates or training exposure.

We sampled two independently seeded streams to at most 1,536 tokens per theorem per model. Either can be first and the other supplies the fresh restart. Both orders give **480 replays per model on 240 problems**. The order swap does not double the independent sample size. With equal restart caps, both orders have identical two-attempt coverage. At checkpoint t, stop on a verified success and restart on an already finished failure. Only a still-generating, unsolved attempt presents a choice. For b tokens remaining, continuing uses the original stream through t+b, and restarting uses the other stream through b. Unused tokens from early stops are not reallocated. One long attempt has no intermediate check.

Our primary comparison was t = b = 768. The simple continuation policy keeps every live attempt. The learned rule estimates continuation success minus restart success from 12 prefix and Lean features. We fitted it exclusively on 139 live Phase 3C prefixes and froze it before collecting the new samples. We omitted the three token-surprise features unavailable on this CPU backend. Transfer across checkpoints, models, data and precision is challenging. This is one lightweight predictor, not an upper bound on learning. The hindsight selector takes any available success and resolves ties by fewer generated tokens.

## Main results

| Prover and dataset | One long | Two short | Continue live | Learned | Hindsight |
|---|---:|---:|---:|---:|---:|
| Goedel, Workbook | 168 | 170 | 176 | 171 | 178 |
| Goedel, miniF2F validation | 139 | 142 | 147 | 145 | 149 |
| DeepSeek, Workbook | 172 | 178 | 179 | 179 | 179 |
| DeepSeek, miniF2F validation | 167 | 174 | 173 | 174 | 174 |

Each row is out of 240 replays on 120 theorems. Combined across the two datasets, Goedel continuation gained **2.29 percentage points** over restart (95% interval +0.21 to +4.58). DeepSeek gained **0.00** (−0.63 to +0.63). The learned differences were +0.83 (−0.42 to +2.08) and +0.21 (0.00 to +0.63). The DeepSeek gain amounted to one replay. Goedel continuation saved 9.05% of output tokens per solve versus restart, DeepSeek 3.76%. The learned rule saved 3.20% and 0.02% respectively.

Even hindsight gained just 4/480 for Goedel and 1/480 for DeepSeek over always continuing live attempts. This measures opportunity on the recorded sample. Our predeclared test for small opportunity compared hindsight with restarting and required the upper confidence limit to be below three points. **We did not establish that claim across all four cells.** Goedel's hindsight gain over restart was 3.13 points overall (1.46 to 5.21). A stronger assertion that no useful decision exists would be unwarranted. For example, at 256 + 1,280, Goedel hindsight improved by 22/480 over the better fixed action.

Reported primary intervals are pointwise percentiles from 10,000 paired theorem bootstraps. They include both orders and hold the transferred model fixed. Pooled results give both datasets equal weight in the observed sample. Rare events can produce degenerate empirical intervals. For that reason the result files also include a conservative one-sided exact upper bound on the probability that at least one replay on a theorem offers an exclusive continuation success, which bounds average gain over restart. At 120 problems, even zero occurrences leaves a 3.59% upper bound after Bonferroni correction across four cells. Secondary analyses are exploratory.

## Why the results change

![Fixed prefix budget comparison](runs/phase4/budget.png)

**1. How often a decision occurs.** Goedel had 286 first successes, 80 completed failures and 114 live decisions. DeepSeek had 337, 125 and 18. Median generations were 373 and 168.5 tokens respectively, with different tokenizers. Among live decisions, both actions failed 89 times for Goedel and 15 times for DeepSeek. Only 19 and 2 replays respectively had different success outcomes. Retrying completed failures recovered 16 and 13 additional successes. These gains require no learned decision about an unfinished proof.

**2. How much time a new attempt has to catch up.** We held the checkpoint at 256, reused exactly the same prefixes, and varied only the remaining allowance. Both actions received the same additional tokens within each comparison.

| Additional allowance | Goedel continuation minus restart | DeepSeek continuation minus restart |
|---|---:|---:|
| 256 | +14.79 points [10.42, 19.38] | +4.38 [1.66, 7.29] |
| 1,280 | −0.21 [−1.25, 0.83] | −0.83 [−1.88, 0.00] |
| Paired drop in the advantage | 15.00 [10.63, 19.58] | 5.21 [2.71, 7.92] |

With only 256 additional tokens the continuation gain was positive in all four model and dataset cells. Goedel gained 18.33 points on Workbook and 11.25 on miniF2F. DeepSeek gained 3.33 and 5.42 respectively. The DeepSeek Workbook interval includes zero. At the tight budget, a single uninterrupted 512-token call already solved 259 Goedel and 333 DeepSeek replays, close to continuing live proofs (261 and 341). The comparison against two short attempts makes the gains look much larger.

On the 307 live Goedel prefixes at 256, continuing to 512 solved 104. A fresh 256-token attempt solved 33. Giving the fresh stream 512 tokens solved 111. For DeepSeek the corresponding counts were 50, 29 and 55 on 116 live prefixes. The last comparison gives the restart more compute after the decision. It is a diagnostic for the head start, not a fair deployment policy. This evidence is consistent with proofs needing enough uninterrupted space. It cannot prove that prefix content has no value. Conditioning on a still-live stream selects a different population from fresh attempts.

**3. Whether a one-draw win repeats.** At 768 we took all unsolved live first streams in the preassigned A order, without looking at either action outcome. For each we generated two fresh continuations from exact token IDs and two independent restarts. Goedel continued successfully 20/102 times versus 6/102 restarts. The difference was +13.73 points [5.88, 22.55] across 51 prefixes. Nine had more successes by continuing, 42 tied, and none favored restarting. Among the nine original continuation-only wins, six again favored continuing and three tied. There were no original restart-only wins in this A subset. DeepSeek scored 4/18 vs 2/18 on nine prefixes. Only one prefix favored continuing. These conditional results cannot be extrapolated to all theorems. All confirmation draws used fresh seeds.

**4. Does asking for shorter proofs change the effect?** After seeing the main results we ran a paired Goedel follow-up using the same theorem seeds and caps. The single instruction change requested a short plan and concise tactics without further comments. Mean output dropped by 68 tokens [40, 97]. At 256 + 256 the continuation advantage fell from 14.79 to 10.83 points. The change was −3.96 [−8.96, +1.04]. At 768 + 768 it fell from 2.29 to zero, with a change interval of −5.21 to +0.42. The instruction affected length, but its effect on the continuation advantage is inconclusive. It could also change proof strategy.

## Reliability and limitations

The GPU was occupied when sampling was planned. Both models used CPU llama.cpp Q8_0, temperature 0.7, top-k 20 and top-p 0.95. Both used the same proof-body task with assistant prefill through the statement and a Lean plan comment, using their respective chat markers. This controls the task but differs from DeepSeek's [recommended free-form planning setup](https://huggingface.co/deepseek-ai/DeepSeek-Prover-V2-7B). Its original tokenizer handled text externally. The converter needed a vocabulary metadata override for the individual-digit variant. The decoder consumes token IDs only. Do not rely on the exported GGUF's built-in tokenizer. Both source shards were checked against their published hashes. Results describe these particular configurations. Phase 3C used BF16 on a different sample, so its differences cannot be attributed to one cause.

Across all conditions we generated 1,680 streams or suffixes and 760,546 output tokens. All 3,257 distinct requested endpoints were kept. All 999 accepted endpoints passed a separate Lean recheck with matching proof bodies and axiom reports. Endpoints can belong to the same theorem. Failed checks, format rejections, resource errors and timeouts counted as unsolved. We enumerated every possible success assignment for the four Goedel and six DeepSeek unresolved main-run worker limits. The fixed-policy continuation gap at 768 ranged from +2.08 to +2.71 points for Goedel and stayed at zero for DeepSeek. Two additional Goedel continuation repeats hit the limit. Even counting both as successes would only increase the observed conditional advantage. All six concise-run timeouts together moved its 768 gap between −0.42 and +0.42. The independent recount checked both fixed strategies, one long attempt and hindsight at every budget. The test suite passed all 54 checks.

CPU batching makes serial latency comparisons inappropriate here. Token savings count generated tokens, including stopping tokens, and exclude prefill, verification and routing overhead. The study concerns whole-proof token continuation. A token cutoff can fall inside a comment or tactic. We make no claim about the value of verified sublemmas, edits or tactic-level search.

## Novelty and submission judgment

A targeted arXiv and web review found substantial prior overlap. This was a scoped literature search, not an exhaustive priority claim.

| Prior work | Overlap and distinction |
|---|---|
| [It's the Problem, Not the Path](https://arxiv.org/abs/2609.03436) | The closest conceptual precedent. It already compares continuing math reasoning with starting over across budgets and distinguishes a computational head start from new capability. Our main explanatory result extends that question to Lean. |
| [Repair, Retry, and the Cost of Hindsight](https://arxiv.org/abs/2610.22698) | The closest Lean negative result. It controls exposure to completed failed proofs, diagnostics and retry instructions. We study a live stream before the final verdict. |
| [Continue or Restart?](https://arxiv.org/abs/2610.35971) | Studies task difficulty and within-task selection for coding agents. Its matched restart analysis already challenges the premise that better failure prediction yields useful decisions. |
| [Expanding LLM Reasoning](https://arxiv.org/abs/2610.05584) | Tests branch placement with held-out continuations. A simple late-position rule competes with learned routing. Our checkpoint and alternatives are different. |
| [Optimizing the Cost-Quality Tradeoff of Agentic Theorem Provers in Lean](https://arxiv.org/abs/2606.04883) and [Fix, Not Just Resample](https://arxiv.org/abs/2610.26942) | Report gains from rerouting lemma decompositions or repairing rejected tactics. Both use richer actions and feedback. Our findings are compatible with theirs. |

The most defensible contribution combines Lean-checked live prefixes, repeated action samples and an explicit separation between retrying completed failures and routing unresolved attempts. The broad budget explanation is already in the literature. [ICML 2027's Negative Results criteria](https://icml.cc/Conferences/2027/ContributionTypes) require a substantive change in understanding and set a high originality bar. As a standalone main-track paper I would rate this weak. A focused formal-reasoning workshop submission is more plausible. Before investing further, the strongest new question would be whether a Lean-certified intermediate state predicts gains beyond the token head start, tested against equal-length unverified prefixes on fresh theorems. That question remains open here.

See the [Goedel results](runs/phase4/goedel/results.json), [DeepSeek results](runs/phase4/deepseek/results.json), [paired sensitivity analyses](runs/phase4/sensitivity.json) and [reproduction instructions](README.md).
