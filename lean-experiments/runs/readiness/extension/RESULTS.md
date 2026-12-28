# Research log • replication, earlier branching and external validation

All collections and the isolated verifier audit finished. Use the conservative results below for decisions. [Locked plan](PLAN.md) · [Independent mathematical checks](CHECKS.md) · [Results reproduced with separate arithmetic](crosscheck.log) · [Replay instructions](README.md)

## Decision record

A draw starts with a capped proof attempt. Upon failure the oracle can restart for 256 tokens or buy two independent endings from token 128. The expanded oracle may instead buy one 192-token ending from token 64. The number being bounded is the absolute success advantage over always restarting, averaged over **all** initial draws. Each cell below is an upper confidence limit, in percentage points. None measures the observed improvement of a deployed policy.

| Model and workload | Actions beyond restart | Original frozen analysis | Fresh verdicts only¹ | Conservative audit¹ | Below 2 pp after audit? |
|---|---|---:|---:|---:|---|
| Goedel, Workbook | Two midpoint endings | 2.15 | 2.16 | **2.32** | Inconclusive |
| Goedel, Workbook | Midpoint or early | 3.47 | 3.55 | **3.87** | Inconclusive |
| DeepSeek, miniF2F | Two midpoint endings | 1.48 | 1.30 | **1.90** | Yes, conditional on the isolated endpoint |
| DeepSeek, miniF2F | Midpoint or early | 3.22 | 2.55 | **4.11** | Inconclusive |

¹ The generation design and four-test family were frozen before sampling. All new limits use individual error 0.0125 for simultaneous coverage of at least 95% under their assumptions. The first column of numbers reproduces the original worker outcomes as collected. We found evidence that a fixed binary endpoint assumption failed on those workers. The two right-hand analyses were added **after** observing the issue. Neither is a pristine prospective replication of an isolated verifier protocol. They use the same four-test calibration, with no selection of the smallest bound. The conservative column protects all affected draws as described below. There is no simultaneous coverage claim across alternative verifier definitions.

The external midpoint price was 926 against a maximum passing price of 986. Its single-test null tail bound is .003430, at most .01372 after multiplying by four. The original DeepSeek Workbook study is a separate single test. Its **1.48-point** one-sided 95% upper limit survived the entire recheck, with no changed resolved binary outcomes. It is outside the four new tests.

This supports a precise claim about DeepSeek under the fixed midpoint choice. We cannot claim restart is globally optimal, that Goedel exceeds the margin, or that the early retry causes a large gain. Enlarging the oracle both creates more opportunities and makes the upper score less precise. Subtracting endpoints does not estimate the effect of adding a checkpoint.

## What was measured

| Quantity | Goedel-Prover-V2-8B | DeepSeek-Prover-V2-7B |
|---|---:|---:|
| Workload | Lean-Workbook fold 4 | miniF2F test |
| Eligible theorems | 1,888 | 242 |
| Draws with replacement / distinct IDs | 1,680 / 1,124 | 1,680 / 242 |
| Four endings with mixed outcomes | 186 | 114 |
| Midpoint triggers after independent reference | 105 | 50 |
| Additional draws needing an early screen | 1,102 | 936 |
| Early successes there / additional full triggers | 41 / 25 | 42 / 13 |
| Midpoint experiment cost | 6,066 | 5,114 |
| Including earlier branching | 8,192.25 | 6,481.5 |
| Generated output tokens | 1,807,029 | 1,174,492 |
| GPU segment hours | 5.14 | 2.65 |
| New endpoints excluding absorbed copies | 11,720 | 8,734 |
| Original unknown endpoint calls | 0 | 41 |
| Original duplicate status disagreements | 0 | 26 |

The studies used 14,673.75 output equivalents and 2,981,521 generated tokens combined. GPU segment hours exclude idle time, generation startup, verification and the time waiting for the GPU. The same prefix and retry caps were used in both runs. Each full, midpoint and early ending cost 1, .5 and .75 units respectively even with early EOS. Token-equivalent budgets ignore verification time, padding, prefill and the varying cost of generated tokens.

I used the local miniF2F test declarations after checking compatibility and freezing the design before generation. Only formal statements entered the study. All 244 elaborated with the intended open declarations. Two prompts exceeded the fixed 512-token width, **imo_1965_p2** and **aime_1989_p8**. The 242 eligible IDs have 236 normalized templates. None matches the Workbook population by that check. This is a separate measured workload with a defined empirical distribution. Semantic overlap and exposure during pretraining are possible. This split has now been used and should no longer be described as sealed. [Eligibility](workload.log)

[Goedel results](goedel-result.json) · [External results](external-result.json) · [Acquisition and sampler checks](checks.log) · [Goedel accounting](goedel-accounting.json) · [External accounting](external-accounting.json)

## Verifier finding and controls

Seven external theorem-token combinations had both a resolved success and a resolved resource failure on repetition. The error messages include kernel deterministic timeouts. This happened even though the worker requested the initial environment. We have not isolated the exact internal Lean mechanism. There were also 26 disagreements between the first and second checks on external candidates, already coded as unknown. These counts overlap and must not be added. Both issues matter because a persistent worker may make otherwise independent draws dependent.

After detecting this problem, I locked [a follow-up check](FRESH.md). Each distinct theorem and token string was parsed and scored twice, with separate pristine REPL processes for any required Lean calls and one Lean thread. Heartbeat, recursion and wall watchdog settings were the same. The check includes all decisions from the original DeepSeek confirmation through its primary depth, plus both new studies. The post-run results follow.

| Workload | Distinct strings rechecked | Double checks disagreeing | Unresolved strings | Recorded resource failures now solving, counting repeats |
|---|---:|---:|---:|---:|
| Original DeepSeek | 5,367 | 0 | 3 | 0 |
| Goedel | 10,908 | 0 | 0 | 10 |
| External DeepSeek | 7,045 | 0 | 11 | 36 |

Agreement includes two unresolved outcomes for the same string. The previous DeepSeek worker panic about a power exponent recurred in the isolated checks, with the affected unresolved draws fully charged. The 26 external duplicate disagreements all solved on the isolated checks. The new reruns use exact string identity for verification efficiency. Every occurrence remains a separate generation draw.

[Prior check](prior-fresh.log) · [Goedel check](goedel-fresh.log) · [External check](external-fresh.log) · [Discrepancies](issues.log)

### Why charge entire draws?

Imagine that every potential generation had been evaluated under a reliable, fixed isolated endpoint from the outset. When all required binary verdicts on a draw agree across the original and fresh checks, the observed decisions and required generation route are identical. When a discrepancy or unknown occurs, a different route could require unavailable samples. Charging the maximum price of 20 dominates every completion of that draw. This applies even when the uncertainty itself depends on the generated tokens. Other potential samples must be unchanged by batching, missingness and rerouting. Under this coupling, passing on the upper price implies passing in the ideal experiment on the same tickets. Thus the conservative prices retain the null protection for that fixed target. This is a mathematical sensitivity argument, conditional on accurate unflagged outcomes and fixed sampling laws. The data do not prove the assumptions.

Affected midpoint / expanded draws were 5 / 6 for Goedel and 31 / 36 for the external study. The earlier DeepSeek run had only its two original unresolved draws. On the external midpoint, allowing for the affected draws raised price from 693 to 926. The chance that a new random rounding ticket vector would still pass on those conservative scores is about 99.999%. This is a diagnostic conditional on the observed data, unrelated to power in a new study. On Goedel the lowest possible conservative price is 988, already above 986. [Ticket sensitivity](ticket.log)

A separate bookkeeping interruption occurred before the final stage of the external run. Draw 63 terminated at token 99. Earlier retries were possible, but later midpoint endings had to repeat the terminal failure. The inherited verifier expected the original label in a batch containing only retries. A wrapper retrieved the already committed original verdict, checked token identity and passed the parent to the guard. All 449 pre-interruption raw and verification files listed in the recovery record were preserved. No seeds or subjects were replaced. [Recovery details](recovery/NOTE.md)

## Mathematical audit and comparison

An independent dynamic program and separate integer checks reproduced the earlier proof inequalities, optimized table validity, original price and significance thresholds. The earlier proof should leave the fourth screen ending unused when constructing the auxiliary walk. This is an indexing clarification. I found an exact counterexample to a stronger possible claim that the fitted estimator always improves on counting. Its universal validity and the expected-value comparison for the closed-form score survive. The extension directly bounds the maximum over the three actions, with a generalization to more earlier cuts. See [technical checks](CHECKS.md).

Across the original ledgers, development and new runs the audit found 67,587 distinct segment keys, excluding intentionally repeated controls. All new stream derivation, prefix, end and score accounting checks passed. None of the 11 descriptive within-trigger permutation checks on either study was significant at .05. External tests have limited power, with only 49 complete resolved triggers. They cannot rule out dependence.

Under the original recorded binary labels, adaptive replay counting through depth eight used 5,024.5 equivalents on Goedel (54 retained, nominal upper 2.01 points) and 4,263 on external DeepSeek (27 retained, nominal upper 1.11 points). The corresponding frozen fitted score used 6,066 and 5,114, with nominal upper bounds of 2.04 and 1.38 points. This comparison grants short-circuiting savings and is descriptive. Its raw verdicts share the reliability limitations above. The data give no case for universal superiority over adaptive counting.

## Research decision

Continue the methods direction with a narrower empirical claim. The earlier DeepSeek result is supported by a genuinely separate workload under a conservative endpoint check. The result does not extend automatically to another model or a richer oracle. The most important implementation change for future prospective tests is to isolate verifier state before the first sample. The theoretical challenge is a tighter score for the earlier-action maximum that preserves selection correction and handles verifier ambiguity. The four tests are closed. Additional draws cannot be appended to turn an inconclusive result into a pass. No paper drafting was done.
