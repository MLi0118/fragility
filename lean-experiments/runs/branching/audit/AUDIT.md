# Independent audit of sparse branching certificates

**Decision.** The amplification theorem, 805-theorem guarantee and original 83.5% ceiling survived the audit under the definitions below. The upper bound can be tightened. The main empirical risk is that the guarantee could be driven by proofs which have already terminated at the cut. Prepare a sampler and verifier pilot before a large campaign.

I rederived the results using the [research note](../REPORT.md) as the claim to be tested. This is a second derivation and an independent implementation by the same assistant. It has not had independent human review or proof-assistant verification. No new prover samples, Lean runs or sealed test evaluations were used.

## Scope that must appear in the theorem

* Each trial draws an iid theorem from one workload with arbitrary latent prefix law ν. A new prefix has failure parameter X with law ν, and fresh failure probability q = Eν X. A fresh draw samples a prefix and an ending. Repeating a saved prefix draws another independent Bernoulli verdict with that X. Fresh prefixes are independent within theorem. Absorbing EOS states are included.
* Model, prompt, endpoint, decoder and verifier are fixed. For one fresh restart versus two independent suffix retries the unconditional expected improvement of a perfect selector is G = E[X(Q−X²)₊]. Let π = E[QX(1−X²)] and e = E[QX(1−X)]. An actual deployment selector can see a failure and choose between exactly those actions. It has no information about future random draws.
* Binary audit protocols see verdicts and prefix lineage. For the ceiling, choose L = 3 or 4 once, a common multiplier a, a fixed planned N ≤ 1,000 and a deterministic hit allowance k. Each completed trial must have hit rate ae (L=3) or aπ (L=4) **for every workload conditional on every earlier history**. A randomized tree may change from one trial to the next under that constraint. Every trial starts with a fresh draw. Additional fresh draws cost 1 and suffixes cost 1/2 including terminal states. Trials run serially. Passing needs N−k clean reports in the first N trials within B=1,650. Only an incomplete final trial may be censored when the next call would exceed B. Any early pass can be padded by hypothetical complete trials.
* The original calibration requires BinCDF(k,N,aτ) ≤ .05. The conservative null cutoffs τ solve 2τ−τ²=.02 or τ−4τ³=.02 on their first increasing branches. A second, broader class below requires only that the corresponding **uncapped** deterministic count rule controls size under every G ≥ .02. Conditioning on a favorable realized cost, selecting a rule after looking at outcomes, mixing L across trials, pooling correlated controls, or using full transcripts to make the final decision falls outside the upper bound.
* Power is the probability of certifying G < .02. The number bounded is the supremum over the audit class of its **minimum power over workloads with π ≤ .011**. The 1.1% condition is unnecessary for false-pass control. The ceiling does not apply separately to each easy workload. Neither theorem proves restart universally optimal.

## 1. Amplification

Use r fresh restarts and m suffix retries, r,m ≥ 1. Put πᵣₘ = E[Qʳ X(1−Xᵐ)] and L = r+1+m. With L calls the optimal uniform multiplier for a binary report of probability aπᵣₘ is L/m.

The all-failure branch of the first r+1 fresh draws followed by any successful suffix from the first contributes πᵣₘ. In the branch with exactly one fresh success, require J independent failures from that successful prefix for J uniform on 1,…,m. For any designated successful position the probability is

$$ E[Q^r(1-X)(X+X^2+\cdots+X^m)]/m=π_{rm}/m. $$

There are r+1 such disjoint positions. This proves attainability, including r=m=1. The successful prefix must be available for replay.

For the exact-multiplier upper bound there is a simpler argument. Take X=Q=1−ε constant. The protocol cannot hit on the all-failure path, since the required report probability at X=1 is zero. Fix independent algorithm randomization. Along that path at most L calls are planned and the chance of any success is at most Lε. Divide by (1−ε)^(r+1)(1−(1−ε)^m) and take ε down to zero.

For the stronger domination-only statement use X=1−t with probability t and 1 otherwise. Then Q=1−t². The gain E[X(Qʳ−Xᵐ)₊] is m t²+O(t³). The all-failure path defines potential draws on fixed lineages, each with marginal success t². A union bound for the first success suffices even with repeated prefixes. The report must vanish on the all-failure workload. Without that condition a constant hit trivially dominates much larger multiples. For example with r=1,m=2, G ≤ 1/4 so a constant hit dominates 4G. This stronger version also needs the binary information restriction. Exact multiplication and uniform dominance are different claims.

[checks.py](checks.py) enumerates 2,000 small rational settings across r,m=1,…,4 and directly sums over ordered fresh prefix assignments. All identities passed.

## 2. The 805-theorem construction

For the [specified sibling-first protocol](../REPORT.md), at fixed q,x the hit probability is

$$q[x^2(1-x)+2x(1-x)(3+x)/4]=1.5qx(1-x^2).$$

Use at most 805 complete units, require 789 clean and stop inconclusively if the budget prevents completion. A pass implies at most 16 hits in a hypothetical uncensored sample. The same implication holds under predictable changes preserving the conditional report law. In the original argument π ≤ 1/4 follows from conditional Jensen. For w=qx(1−x²), g=x(q−x²)₊ and s=w−g, V=w^(3/2)/√s has conditional expectation bounded by max{2q(1−q), (3√3/4)q^(3/2)√(1−q)} ≤ 1/2. Use V=0 when w=0. Indeed each branch of s=min{w,(1−q)x³} bounds V by a q-dependent constant times 1−x before taking the maximum. Hölder on w=s^(1/3)V^(2/3) gives G ≤ π−4π³. Section 4 independently proves a stronger local cutoff without that argument.

The one-sided binomial probability at p=1.5×.020032 is 0.0497405868. At p=.03 it is 0.0505211930. Dropping the correction would leave an inadequate size argument. The latter number alone does not demonstrate an attainable false-pass rate over 5%. A simple alternative is N=806 and 16 hits, using G ≤ π alone.

### Short proof of the budget bound

Conditional on a theorem, let μⱼ = E[Xʲ|T]. The cost probabilities at 1.5, 2, 2.5 and 3 follow by enumerating two successes, three failures, a split followed by no further suffix, and the two remaining branches. They are 1−2q+μ₂, μ₃, (2−q/2)(q−μ₂), μ₂−μ₃+(q/2)(q−μ₂). The claim E[(3/2)^(2C−4)] ≤ 1+9π/4 reduces after scaling by 24 to

$$ P=8-40q+45q^2+(2+9q)μ_2+(30-54q)μ_3\ge0. $$

There is an elementary proof without the original Bernstein routine.

* For q ≤ 5/9, Jensen gives P ≥ 8−40q+47q²+(39−54q)q³ ≥ 8−40q+47q²+9q³. The tangent to q³ at 2/5 gives a lower bound 47q²−35.68q+6.848, positive by its negative discriminant.
* For q ≥ 5/9, use μ₃ ≤ μ₂. The coefficient on μ₂ becomes 32−45q. For q ≤ 32/45, use μ₂ ≥ q², giving P ≥ 8−40q+(77−45q)q². Up to q=.6 this is at least 50(q−.4)². From .6 to 32/45 it is at least 8−40q+45q², increasing and positive there.
* For q ≥ 32/45, use μ₂ ≤ q and obtain P ≥ 8(1−q).

On overflow, twice the total charge is at least 3301. Markov bounds its probability at π ≤ .011 by (1+9×.011/4)^805 (2/3)^81 ≤ .000001924. The original exponent 80 is conservative. Subtracting overflow from BinCDF(16,805,.0165) gives power ≥ **81.6267%**. The argument permits dependence between hit and cost on the same theorem.

## 3. Independent ceiling check

[Independent checker](independent.py) · [Optional search for dual coefficients](search.py) · [Run output](verification.txt)

The checker uses the Python standard library only. It imports no original LP, moment code, statistics library or simulator. It retains all 51 ordered histories at cap three and 291 at cap four, including root, labeled prefixes and branching order. The original method merged symmetric histories. For any L the probability polynomial of a concrete path is the product over prefix groups of Eν[Xᶠ(1−X)ᵘ], where f and u count failures and successes. Inclusion-exclusion expands it in the monomials of μ₁,…,μ_L. The first L moments range over a set with interior because mixtures of L+1 distinct atoms give an invertible Vandermonde system including normalization. Thus exact equality for every theorem type implies polynomial equality. The checker compares every four-call path polynomial against its direct likelihood on the adverse population.

Take Q=.98, X=.994257 with probability .98/.994257 and zero otherwise. Here G=0 and π=.01099947844014… . Any uniform guarantee must work on this workload. For a vector w of rational monomial prices, let Pₕ be the path polynomial and ℓₕ its direct likelihood there. Minimize over all ordered trees the expected path charge f(C) minus the linear functional w applied to the hit polynomial. At a nonempty history h the possible terminal values are ℓₕ f(Cₕ) and ℓₕ f(Cₕ)−w·Pₕ. Each possible next prefix contributes the sum of its two child minima. Take the minimum among these choices recursively, forcing a first draw. The leaf likelihood already includes the whole path. Randomization cannot lower a linear objective. If the minimum is b and the target polynomial is H, every exact multiplier tree satisfies

$$E[f(C)]\ge b+a\,w\cdot H.$$

Any w works. The optional LP only proposes w. The checker evaluates these minima exactly using rationals, so even an incorrect solver cannot validate an invalid support.

With f(C)=C the independent proof recovers the original ceiling via conditional Hoeffding. For each N,k the count calibration imposes a minimum a. Use this to lower-bound the cost of each potential trial. At least R=N−k trials must finish to pass. For intervals of N, the largest N gives the weakest constraint on a and the smallest N the highest binomial power and easiest cost constraint. Recursively subdivide intervals until each is excluded. All threshold guesses are checked by direct integer binomial sums. Every k ≥ 40 is inadmissible even at N=1,000 and maximal a. Each remaining set contains 39,220 pairs with 0 ≤ k < N ≤ 1,000.

**Stronger upper bound.** Set z=21/20 and f(C)=1−z^(4−2C). Two exact backward inductions give lower affine supports with slopes .101238 and .178618, intercepts at least −.151394587 and −.267464504 respectively. If the larger support is d then E[z^(4−2C) | past] ≤ M=min(1−d,z²). Conditional iteration and Markov give

$$P(\text{pass})\le P(\textstyle\sum_{i=1}^{R} C_i\le B)\le z^{2B-4R}M^R.$$

This applies to adaptively chosen equivalent trees via hypothetical completion, provided each tree has the required hit law given the past. M ≤ z² ensures monotonicity in R. Combining with the binomial bound yields **less than 81.79%** for cap four under the original calibration. Cap three is below 77.7% by the mean-cost check alone. Thus the original plan is within 0.164 percentage points of optimal worst-case power for the stated family.

## 4. Counterexample to extending the tighter ceiling and a repair

The original calibration is stronger than necessary. A simple improvement near the two-point boundary follows by setting η=.01 and using the preceding g,w,s. On the active branch q>x²,

$$ηg-s=x[η(1-x²)-(1-q)(η+x²)].$$

Multiplying by 1−q and maximizing the quadratic in 1−q yields at most

$$η²(1-x)\frac{x(1-x)(1+x)^2}{4(η+x²)}\le .00014(1-x).$$

Indeed x(1−x)(1+x)² ≤ x+x² ≤ 5.6(.01+x²) by the negative discriminant of their quadratic difference. On the inactive branch ηg−s ≤ 0. Average given q and cancel 1−q, treating q=1 separately. This proves **π ≥ 1.01G−.00014**. Hence G ≥ .02 forces π ≥ .02006.

Thin each hit of the fixed trial independently with retention 1.4972/1.5, leaving costs unchanged. At N=805,k=16 the uncapped size bound is .04996991 and uniform power is at least **81.8161%** after the overflow debit. This exceeds 81.79% because it uses a different calibration. The effect is too small to warrant a new empirical campaign on its own.

**A broader ceiling.** Require only validity of the untruncated deterministic count test, retaining the exact hit polynomial and other design restrictions. Put mass (1−q)/(1−x) at x and the rest at 1, where x=.103 and q=.77091489. This legal null has G=.0200000001335… and π=.020063931348… . Any such test must have BinCDF(k,N,aπ) ≤ .05 at this actual null. The transformed-cost proof then bounds four-call power on the original adverse alternative by **less than 81.96%**, independently of which analytic null inequality is used.

For three calls use the same two-atom formula with (x,q)=(.89,.987) under the null and (.05,.71) under the alternative. These give G₀>.02, π₁<.011 and e₀=.01141959, e₁=.010295. The likelihood-ratio second moment for the uncapped hit bits is [1+a(e₀−e₁)²/(e₀(1−ae₀))]^N. Cauchy–Schwarz bounds power by the square root of .05 times this second moment, at most .26557 for a ≤ 3,N ≤ 1,000. The untuned binomial ceiling in Section 3 was much looser for three calls. The resulting bracket on optimal worst-case power in the broader family is **[81.8161%, 81.96%)**. It still excludes tests whose size guarantee relies on budget censoring, variable multipliers, random final thresholds or richer observations.

## 5. Failure modes tested

| Changed assumption | Consequence |
|---|---|
| Identical random stream for sibling endings | X=Q=.5 gives G=.125 for independent retries. Cloned endings yield zero hits and cost at most 2 per trial. The 805 audit would certify with certainty against the intended independent target. |
| Marginally correct trials with dependence across the workload | Draw one cluster for the entire study, always failing with probability .8 and X=Q=.5 otherwise. The marginal workload has G=.025. With probability at least .8 the audit sees no hits and certifies. |
| Uncharged terminal suffixes or cheaper realized generations | A lower actual cost preserves a conservative cap if charges remain reserved. The optimality ceiling can fail if savings can be reused. Charging .55 instead of .5 also makes two suffixes unaffordable under a retry budget of 1. |
| Rare opportunities | Mix 95% absorbing failures with 5% X=Q=.5. G=.00625 while the oracle gains .25 conditional on an eligible original failure. A workload guarantee alone can hide large conditional gains. |
| Binary report required only in expectation over previous trials | Equal marginal hit probabilities do not give independent binomial counts. Reusing one random trial many times fails the proof. |
| Outcome-dependent cut, adaptive controller across cuts, changed prompt or verifier | The target action set or the conditional distribution changes. The oracle bound must be rederived for that intervention. |

## 6. Experiment readiness

[Independent development record recount](records.py) uses raw token lengths, EOS markers, arm seeds and endpoint verdicts. It does not import prior summaries. In Goedel there were 51 nonterminal originals at 768, 40 eventual failures there and 1 exclusive success out of 240. On amc12a_2020_p21 the original and both suffix verifications reached worker limits. Reassigning those unknowns can increase the count to 2/240. DeepSeek had 10 nonterminal originals, including one already accepted at the checkpoint, 7 eventual failures and zero exclusive successes out of 240. These are the staged events, not an evaluation of the sibling-first procedure. Existing trials were stratified and inspected. They establish neither the .011 planning condition nor the actual sampler law.

The current [job generator](../../../phase4.py) schedules repeat draws only for unsolved nonterminal prefixes. The new audit also needs successful prefixes. Fresh generations currently extend a running decoder while extra suffixes rebuild a saved prefix. The token IDs and settings support the intended comparison, but batching, floating point, PRNG state and verifier timeouts can change the law. The previous collaborator run also encountered a declaration audit failure. Resolve the environment for any runner used.

**Pilot first.** Use disjoint development problems, for example 50–100 per model, to validate execution. Use the same segmented execution and independent random suffix streams for *every* completion, including fresh and original attempts. Define this sampler as the target. Check exact saved IDs and state, segment boundaries, fresh versus replayed logits or distributions, seed isolation, EOS, verifier stability and stop rules. Replay scripted branch patterns including both successes and splits. Freeze handling of missing verdicts and verify any fallback conservatively. Log prefill, decode tokens, cache, verification and wall time separately. A small pilot cannot establish a 1.1% incidence threshold. With zero direct events, 100 iid units still give a one-sided 95% upper bound of about 2.95%.

**Proposed confirmation.** Fix one primary model/workload and a single half-horizon cut before confirmation. Sample theorems iid from a fresh screened pool, with replacement and independent randomness if using a finite empirical distribution. Repeated IDs require independent streams and no outcome reuse. Use a fresh model replication. If samples must be distinct or stratified, justify the sampling law separately. Preserve the sealed test split. Specify whether individual claims, a conjunction, or simultaneous intervals are required.

* The original 805/16 plan at B=1,650 has per-model worst-case power ≥81.62% at π≤.011. For a single joint claim that both models satisfy the margin, require both tests to pass. A level-.05 test on each controls the conjunction by intersection-union reasoning. If both meet the power condition, a dependence-robust lower bound for joint power is only 63.25%. For separate simultaneous claims adjust multiplicity and recompute power.
* If joint replication is essential and a larger cap is justified, 1,200/26 per model at B=2,460 per model with multiplier 1.5 and the simpler G ≤ π rule gives ≥93.04% per model and ≥86.08% joint power under the same condition. [Planning checks](checks.py) verify the arithmetic. These larger designs lie outside the 1,000-theorem ceiling.
* Stress-test a shorter total horizon with a half-horizon cut so that more failures remain live while the nominal price ratio is unchanged. Report the fraction eligible and its uncertainty, workload and eligible gains separately, and direct equal-cost retry success. A failed certificate alone is inconclusive. A genuine reversal needs a paired comparison or a lower bound on gain. Use a separate diagnostic sample for more replications and compare staged, earlier randomized, sibling-first and full-transcript procedures at matched charges. A second executable domain would test generality. Keep discovery, diagnostic and confirmation draws separate.

The most valuable empirical check is whether the result survives when retaining a prefix is a meaningful alternative. The theory is ready for discussion and a pilot. Large-scale confirmation should wait for those implementation checks.

### Reproduce from the project root

    python3 -B runs/branching/audit/independent.py
    python3 -B runs/branching/audit/checks.py
    python3 -B runs/branching/audit/records.py

The first two read no data. The third reads existing Phase 4 development artifacts. The optional search.py regenerates proposed prices with SciPy. Reproducing numerical optimizer choices is unnecessary for checking the hardcoded rational prices.
