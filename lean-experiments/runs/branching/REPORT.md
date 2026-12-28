# How to allocate four proof generations under a hard audit budget

**Result.** One prespecified audit with 805 independent theorem draws has at least **81.626% power** to certify a two-percentage-point workload margin at one-sided 95% confidence, uniformly when the exclusive-success probability π is at most 1.1%. It uses at most four calls per theorem and at most 1,650 full-draw equivalents overall. In the count-test family below, worst-case power cannot reach **83.5%** with up to 1,000 theorems. This leaves less than 1.88 percentage points of room within that family. [Exact checks](verify.py)

The 1.1% condition is for power. False certification stays below 5% for every in-scope workload where the gain is at least two points. We selected 1.1% as a round planning threshold near the [earlier study's](../finite_cert/REPORT.md) 1.14% figure. The result is exploratory method development. No new proofs or verification jobs were run.

## What would be certified?

Use one predetermined prefix cut. Write Q for the theorem's fresh failure probability and X for the failure probability given a freshly sampled prefix of that theorem. We assume E[X|T] = Q, independent fresh draws given the theorem, conditionally independent sibling endings with identical sampler, horizon and verifier, and absorbing terminal states. No feedback insertion or prompt change. All theorem units are iid draws from one workload. The allowed choice after an original failure is one restart or two suffix attempts at the original prefix. A perfect selector knows Q and X before spending its retry budget. The workload gain over always restarting is

$$G=E[X(Q-X^2)_+].$$

It includes originals that succeed. A passing test rules out a gain of two points even for this selector. It says nothing about unrestricted proof repair, learned changes to the sampler or choosing another cut. The event counted in the simplest audit is original failure, restart failure and at least one suffix success. Its probability is π = E[QX(1−X²)]. Also let e = E[QX(1−X)]. We use the [proved inequalities](../../SPARSE_MOMENT_CERTIFICATES.md) G ≤ π−4π³ with π ≤ 1/4, and G ≤ 2e−e². The first bound is increasing on its domain. Prices are fixed caps of 1 per fresh draw and 1/2 per extra suffix, even at terminal states. The audit budget is distinct from the selector's retry budget. Wall time, KV caching, verifier overhead and recycling require separate accounting.

## Recommended fixed plan

Use the following binary trial on each independent theorem. A hit is evidence *against* certification. Generate one fresh completion and a second ending from the same prefix.

* Both pass. Return no hit.
* Both fail. Draw a third ending there. If it passes, draw a fresh independent reference and report a hit exactly when the reference fails. Otherwise return no hit.
* They disagree. Draw a fresh independent reference. If it passes, return no hit. If it fails, report a hit with probability 3/4. In the remaining 1/4, draw a third ending at the saved prefix and report a hit if that ending fails. Use independent randomization.

The conditional hit probability given q,x is
$$q[x^2(1-x)+2x(1-x)(3/4+x/4)]=(3/2)qx(1-x^2).$$
Thus the earlier randomized 3+1 measurement can be implemented by starting with siblings and often skipping the reference. Audit procedures may branch after successes. This is a measurement protocol, separate from a deployed retry policy.

Plan N=805, allow k=16 hits. Certify when 789 completed trials have reported no hit. Stop inconclusively on hit 17 or when the next required call would exceed the budget. Never count partial trials. Equivalently imagine drawing all 805 complete units, then censoring those beyond the cap. Passage implies at most 16 hits in that full sample. This justifies the test despite correlated cost and verdict. Under G ≥ .02, π > .020032, giving a binomial lower tail at most .049741. The cubic correction matters here. Using .02 directly would give .050521, above .05.

### Uniform power proof

For a full trial let C be the charged cost and set μⱼ=E[Xʲ|T]. For a fixed theorem the probabilities of costs 1.5, 2, 2.5, 3, respectively, are

$$1-2q+μ_2,\quad μ_3,\quad (2-q/2)(q-μ_2),\quad μ_2-μ_3+(q/2)(q-μ_2).$$

These imply the uniform moment inequality
$$E[(3/2)^{2C-4}] \le 1+(9/4)π.$$
To check it, multiply the right side minus the left by 24. Conditional on a theorem this gives
$$8-40q+45q^2+2μ_2+9qμ_2+30μ_3-54qμ_3.$$
At fixed q the expression is affine in the distribution of X. A minimum with one mean constraint occurs on at most two atoms, by the lower convex envelope. Substitute weights p and 1−p and atoms x,y with q=px+(1−p)y. All tensor Bernstein coefficients at degree 24 are nonnegative. [verify.py](verify.py) checks these with integer arithmetic using [the moment expansion](../../sparse_moment_bounds.py). For clarity, an atom monomial of degree j contributes the coefficient (i falling j)/(24 falling j) at index i. The analogous simplex rule applies to products of weights. All basis functions are nonnegative.

At ρ=.011, independence and Markov's inequality give

$$P(\textstyle\sum_{i=1}^{805} C_i>1650)\le (1+9ρ/4)^{805}(2/3)^{80}<0.00000289.$$

Subtracting this probability from the binomial CDF at 16 for 805 draws and hit rate 1.5ρ gives **0.81626625 or more** for every π ≤ ρ. This union bound permits arbitrary dependence between cost and hit within a theorem. It is conservative because the procedure can pass early.

## Sharp amplification with adaptive branching

For k independent fresh restarts versus m suffixes, k,m ≥ 1, define
$$π_{k,m}=E[Q^k X(1-X^m)],\qquad G_{k,m}=E[X(Q^k-X^m)_+].$$
Pointwise G's integrand is at most π's. With L=k+1+m binary calls at one cut the **largest uniform multiplier** a for a report of probability aπₖ,ₘ is L/m. The same upper bound holds if the hit probability need only dominate aGₖ,ₘ everywhere and must vanish on the all-failure workload.

**Construction.** Draw k+1 independent fresh completions. On all failures, draw up to m suffixes from the first and hit if any passes, contributing πₖ,ₘ. On exactly one success, choose J uniformly from 1 through m, draw J suffixes from that successful prefix and hit if all fail. This contributes
$$(k+1)E[Q^k(1-X)\textstyle\sum_{j=1}^m X^j/m]=(k+1)π_{k,m}/m.$$
Otherwise report no hit. Stop whenever the outcome is determined.

**Converse.** On a single theorem take X=1−t with probability t and X=1 otherwise. Then Q=1−t², πₖ,ₘ and Gₖ,ₘ are both m t²+O(t³) as t tends to zero. Fix the protocol's random bits and follow its all-failure path. That path prescribes at most L potential draws. Before conditioning on their outcomes each has success probability t², even with repeated prefixes. A first success must occur somewhere on this path. A union bound gives at most Lt² chance of a hit, proving a ≤ L/m. The protocol can use verdicts and lineage only. Prefix text, metadata and stopping lengths may convey additional information outside this model.

For four calls the optimal multiplier is 2, compared with 1.5 before. One deterministic version starts with A. If A passes, require two suffix failures there and then a fresh failure. If A fails, draw B fresh. On B success require one failed suffix of B. On B failure require at least one of two suffixes of A to pass. These disjoint branches sum to 2π. For three calls one can similarly obtain 3e. At fixed N a larger exact multiplier can simulate a smaller one by independent thinning, so it weakly improves optimal testing with randomization. It can cost more. The cheapest way to get a given multiplier depends on the workload.

## Optimizing under a hard cap

The comparison class picks L=3 or 4, fixes a multiplier a for all trials, and requires a binary hit rate a e or a π respectively on every workload. Each trial begins with a fresh draw. Later calls can stop, repeat any saved prefix or use a fresh one, based on the binary history and independent randomness. It uses a fixed count threshold k out of N ≤ 1,000, with binomial CDF at (k,N,aτ) ≤ .05, where τ solves 2τ−τ²=.02 or τ−4τ³=.02 on the increasing branch. Passage needs N−k completed clean trials by the cap. The upper bound permits choosing among equivalent trees from past observations while preserving a. It excludes changing the multiplier, alternative calibrations, full-transcript tests, externally observed theorem features and randomizing the final threshold.

**Linear program.** Group histories by a sorted list of (failures, successes) per independent prefix. Each concrete path into state s has the same likelihood polynomial
$$P_s=E_T\prod_{(f,u)\in s} E[X^f(1-X)^u\mid T].$$
For each action use the sum of path randomization weights, excluding the likelihood. Outgoing weights sum to incoming weights, starting at 1. Each sampling action sends its weight to *each* binary successor. Normalize outgoing weights at a state to implement a solution. This compression preserves hit and cost laws for every workload. Equate the hit polynomial to a times the target, coefficient by coefficient. This is necessary since the first L conditional moments have interior by the Vandermonde construction on L+1 distinct points, and distinct partition products are distinct monomials. Expected cost under a planning law is linear. [designs.py](designs.py) implements this LP.

**Finite power.** At fixed a,N,k and specified planning law, the exact optimal allocation over equivalent trees satisfies a dynamic program. Let V(r,h,b) be the maximum chance of getting r more clean trials with h hits available and b half-units remaining. For each feasible tree let d(y,c) be the probability of hit bit y and cost c in half-units. Maximize

$$\sum_{c\le b}[d(0,c)V(r-1,h,b-c)+d(1,c)V(r,h-1,b-c)].$$

Use 1 for r=0 with h ≥ 0, and 0 for h<0 or insufficient budget. This is an LP at each state since d is linear in the weights. Conditional hit probability stays fixed, so the binomial calibration remains valid. This is an exact characterization. We used a cheaper search and a separate upper bound to measure how much improvement could remain.

**Achievable search.** Minimize expected cost for a grid of multipliers (.5 to 2 by .05 for L=4 and .5 to 3 by .1 for L=3). For each resulting stationary policy and hit allowance k only the smallest valid N can help, since larger N needs more clean trials. With Dᵧ(z)=Σ d(y,c)zᶜ and r=N−k, hard-budget power is the sum of coefficients through degree 2B of

$$D_0(z)^r\sum_{j=0}^k {r+j-1\choose j}D_1(z)^j.$$

The last trial is clean. Evaluate using finite polynomial convolution by FFT. We optimize N for every baseline under the same rule. These are numerical powers for the stated synthetic laws. The proof of the robust bracket does not use FFT or a simulation.

**Upper bound over continuous multipliers.** Take a particular workload with q=.98 and X=.994257 with probability q/.994257 and zero otherwise. It has G=0 and π=.01099947844… . For each L,N,k the binomial criterion forces a minimum multiplier. Lower-bound each trial's expected cost using affine dual supports of the LP at this or higher multipliers. For r=N−k and a cost lower bound c, power cannot exceed either the uncapped binomial CDF or
$$\exp[-2(rc-B)_+^2/(r(L-1)^2)].$$
Indeed at least r trials must finish and each costs between 1 and L. Apply Hoeffding's inequality to the first r costs, or its bounded martingale version under predictable selection. Continue incomplete trials hypothetically to define those costs. [verify.py](verify.py) rounds LP duals to rationals and debits the largest positive constraint residual times 2^(L+1)−1, a bound on the sum of action weights. It rounds τ upward and candidate minimum probabilities downward, verifies binomial inequalities using integers, and excludes every N,k by one of the two bounds. k ≥ 40 is already inadmissible at N=1,000 and maximal multiplier. For the exponential bound it suffices that (rc−B)² ≥ .091r(L−1)² with rc>B. This proves **power below .835** on this workload for both classes, hence the worst-case ceiling. It establishes near-optimality only in the specified family.

## Synthetic results

The table gives percent probability of certification at B=1,650. Each of the first three methods and the last column gets its own workload-specific planning information. The fixed plan is identical in every row. It was developed using these scenarios. Analytic bounds provide its independent justification.

| Workload | π | Staged 4 | Earlier randomized 4 | Best 3 found | Fixed 805 | Best 4 found |
|---|---:|---:|---:|---:|---:|---:|
| Moderate | 1.012% | 75.9 | 88.6 | 88.5 | 88.8 | 93.5 |
| Hard | 0.969% | 65.3 | 80.2 | 86.9 | 91.6 | 91.6 |
| Very hard | 1.080% | 50.3 | 69.7 | 77.4 | 83.5 | 83.5 |
| Small positive gain | 0.879% | 87.0 | 94.9 | 45.8 | 95.8 | 98.1 |
| Frequent | 2.666% | 1.8 | 1.8 | 1.7 | 0.11 | 1.8 |

In moderate, budgets of 450, 900 and 1,650 gave best four-call powers of 45.6%, 73.3% and 93.5%. At 1,650 the moderate plan used a=2,N=721,k=20. Its expected cost per theorem jumps from 2.18 to 2.81 on hard, collapsing power to effectively zero if transferred unchanged. The fixed plan avoids this failure. For frequent, the true gain is zero and π exceeds the margin. More efficient sampling cannot fix a loose population bound. At the two-point boundary the fixed plan has 4.04% exact power. At 3.724 points it passes with probability below 0.00002%.

[Population laws](populations.csv) · [All designs](results.csv) · [Numerical bounds](summary.csv) · [Selected policies](policies.csv) · [Transfer](transfer.csv) · [Fixed plan](fixed.csv) · [Simulation checks](simulation.csv)

The nine scenarios reuse six laws of the [prior study](../finite_cert/REPORT.md) and add easy, hard and very hard with (q,X on failures)=(.30,.96),(.90,.994),(.95,.994). We sampled 600 independent replicate sequences per selected design and law using the joint cost and hit law, seed 971326. Maximum absolute difference from the convolution calculation in the 45 main checks was 3.18 percentage points rounded up. Standard error is at most 2.05 points. The additional fixed-plan check at the boundary returned 6% versus 4.04% analytically. Coverage follows from the binomial proof. Tiny FFT values near zero should be read as numerical approximations.

## Is the condition plausible in Lean?

A [read-only check](archive.py) of [existing Phase 4 development records](../../PHASE4.md) recovers the staged event across the original 240 theorems per model. Use A as the original, B at the full 1,536 endpoint as restart and the two keep suffixes at the 768 cut. Every original full failure missing sibling draws was already stopped at the cut, verified from stored flags. Such a prefix is absorbing and contributes zero. An original success contributes zero by definition. Therefore the staged event is observable even though the richer randomized audit was never run. No reverse-order duplication. Timeouts retain their archived unsolved labels.

| Model | Live at 768 | Live and eventually failed | Also restart failed | At least one suffix passed in that group |
|---|---:|---:|---:|---:|
| Goedel | 51 | 40 | 39 | 1 |
| DeepSeek | 9 | 7 | 7 | 0 |

[Counts by split](archive.csv). The workload rates are 1/240 and 0/240. An illustrative iid one-sided 95% binomial upper limit would be 1.96% and 1.24%, both above 1.1%. These are planning signals only. The sample was balanced by split, previously inspected, and the cut is exploratory for this claim. The small live fraction can make the workload conclusion easy even when conditional repair is useful. Report this denominator and test a cut with materially more live failures. Validate identical suffix sampling and charge real costs before scaling.

## Research decision

Prioritize the general amplification proof, the finite-budget power guarantee and a setting where the certificate becomes inconclusive for a scientifically informative reason. The neighboring work includes [fixed-rollout identification](https://arxiv.org/abs/2609.09245), [controlled sensing with costs](https://arxiv.org/abs/1310.1844), [Bernoulli factories](https://arxiv.org/abs/1507.00843) and [safe testing](https://arxiv.org/abs/1906.07801). These supply relevant precedents for the ingredients. The particular bound with conditional suffix access and an oracle action selector is the candidate contribution. See the [prior review](../../RESTART_NOVELTY_REVIEW.md). Priority remains open.

First test sampler fidelity, the actual spending ratio and the role of early termination on disjoint development problems. Add a same-cost stress test with more live failures and a full-transcript comparator. If changing cuts changes the suffix price, recompute the comparator or explicitly limit it to two affordable alternatives. For final evidence freeze the workload, action set, margin and multiple-testing procedure. A small pilot alone will have weak precision for rates near 1%.

From the project root run the following with NumPy and SciPy. The last command reads the earlier development archive only.

    python3 -B runs/branching/power.py
    python3 -B runs/branching/verify.py
    python3 -B runs/branching/archive.py
