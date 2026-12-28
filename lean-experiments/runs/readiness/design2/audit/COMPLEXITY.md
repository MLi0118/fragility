# What does an optimal measurement buy at study level?

These are new derivations for this audit, pending outside review. Let g₀=.02, and write Δ for a **planning separation** with 0<Δ<g₀. A study should certify with probability at most .05 when G≥g₀, and at least .80 for every workload with G≤g₀−Δ. Measure the hard budget in full-generation equivalents. Use the same iid, conditional independence, ideal endpoint and fixed-cut model as in [the audit](AUDIT.md). Unknown verdicts can destroy any power guarantee.

## A. A cubic bound for the replay count rule

**Class.** Precommit to N iid draws, the doubling gate and an integer j satisfying BinCDF(j,N,.04)≤.05. A pass requires N−j clean draws. An initially flagged draw may count as clean only on first hitting zero with the original paired replay walk. An algorithm may allocate individual comparisons adaptively across jobs and stop work on any subset. It cannot clear by inference from a different prefix. Within this class the worst-case budget needed for the specified size and power is Θ(Δ⁻³) as Δ tends to zero. The result allows arbitrarily sophisticated scheduling.

**Lower bound.** Use a single theorem with prefix qualities X=0,1/4,1/2 and weights ((1−b)/2,b,(1−b)/2), where b=64(g₀−Δ)/3. The mean q=1/4 is fixed. Only x=1/4 contributes to G, giving exactly g₀−Δ. The x=1/2 prefixes are ties. Their flagged mass is 3(1−b)/32 ≥ .05375. This example works on any number of sites by repeating the same type.

First couple all potential permanent indicators. Under the alternative they are iid Bernoulli(.04−2Δ). By the pass requirement the event of at most j permanent flags has probability ≥.80, while at .04 it has probability ≤.05. Binary data processing and the inequality KL(u||v)≤(u−v)²/[v(1−v)] imply

$$N\ge d(.8\Vert .05)\frac{.04\cdot .96}{4\Delta^2}>.018/\Delta^2.$$

If j exceeds .04N, the one-sided variance inequality applied to the null upper tail gives j−.04N≤√(.0384N/19)<.045√N. Hence j≤.04N+.5ΔN.

Now imagine every flag receiving t additional comparisons. At a tie the walk from 1 survives t steps with probability at least C(t,⌊t/2⌋)/2ᵗ ≥ 1/(2√t) for t≥1. Removing holds can only accelerate return. The no-hold expression follows by reflection. The even bound C(2m,m)/4ᵐ≥1/(2√m) follows by induction from the ratio (2m+1)/(2m+2). For odd t=2m+1, the expression equals the next even one, which suffices including t=1.

Let Sₜ count flags that would survive through t extra comparisons among all planned draws. It is binomial, independently of how the actual schedule exposes the tapes. Its mean divided by N is at least

$$.04-2\Delta + .05375/(2\sqrt t).$$

Take t=⌊(320Δ)⁻²⌋ for sufficiently small Δ. The mean is at least (.04+6.6Δ)N. On a pass, Sₜ≤j+B/t because clearing any such flag consumes more than t comparisons, each costing at least one full unit. This necessary condition holds even for a scheduler that can predict the future. If B≤NΔt, a pass requires a downward deviation of at least 5ΔN. By Cantelli's inequality the probability is at most

$$\frac{1/4}{1/4+25N\Delta^2}<.36.$$

This contradicts .80 power, so B>NΔt=Ω(Δ⁻³). The constant and small-Δ regime make this an asymptotic obstruction. Do not extrapolate its constants to the present 1-point planning gap.

**Upper bound.** Pick K,L making the uniform normalized excess ≤Δ/4 using [the two-cap bound](../THEORY.md). This takes K=O(1/Δ), L=O(1/Δ²). Each flag probability under the alternative is at most .04−1.5Δ. Use j=⌊N(.04−Δ/2)⌋. Hoeffding makes both count errors at most .05 for N=ceil(2 log(20)/Δ²). Expected charge per complete draw is at most 3.5+4(K−1). Cap the total at ten times this upper bound times N, rounding up. By Markov the probability of budget exhaustion is at most .10, even with dependence between a draw's cost and label. This gives at least .85 power and the required size.

## B. Signed corrections escape the count-rule lower bound

Keep the same gate and iid calls. At level l use K=2ˡ and L=4ˡ−1. Let Fₗ be the retained flag under these caps. Along the same potential walk, Fₗ≤Fₗ₋₁. By the earlier bounds

$$0\le E[F_l]/2-G\le c\,2^{-l},\qquad c=1/4+1/(2\sqrt2)<1.$$

Define Y₀=F₀/2. For l≥1 let Yₗ=(Fₗ−Fₗ₋₁)/2, computed on one coupled draw. Use **independent samples across levels**, reusing the finer walk to obtain its own coarse flag. These corrections are nonpositive, and E[Yₗ²]=(E[Fₗ₋₁]−E[Fₗ])/4≤c 2⁻ˡ. The same bound holds for Y₀. The expected cost of a sample at level l is at most 4·2ˡ. This follows from the gate price and cancellation of the disagreement probability in the mean duration bound.

Take J=ceil(log₂(4/Δ)), and let Z sum independent sample means with counts

$$n_l=\lceil 400(J+1)2^{-l}/\Delta^2\rceil,\quad 0\le l\le J.$$

Then E[Z]=E[F_J]/2, G≤E[Z]≤G+Δ/4 and Var(Z)≤Δ²/400. Certify if Z≤g₀−Δ/2 and the entire calculation fits. Chebyshev gives false certification ≤.01 and uncapped failure to certify ≤.04 under the alternative. Use a hard cap ten times the expected-cost bound Σ 4·2ˡ nₗ. Markov adds at most .10 to the latter error. The resulting sufficient hard budget is O(Δ⁻² log²(1/Δ)). Carrying incomplete level estimates into the decision without adjustment would change the argument.

The proof is a specialized multilevel Monte Carlo application. [Giles's nested-expectation example, slide 32](https://people.maths.ox.ac.uk/~gilesm/talks/UNSW_23.pdf#page=32) gives the same standard complexity regime for a Lipschitz outer function. [Giles and Goda](https://arxiv.org/pdf/1708.05531#page=6) use antithetic corrections for value-of-information problems. Here a correction is specifically a flag that clears between two boundaries. A conventional baseline can use an original-failure indicator times the positive part of the mean of independent comparison increments and couple finer and coarser averages. Its variance times cost is also bounded at each level by Lipschitz continuity. The possible practical advantage of survival corrections needs testing. These conservative counts are **not** a proposed experiment.

## C. Lower bound beyond the count rule

On the same three-atom family compare b₀=64g₀/3 and b₁=64(g₀−Δ)/3. Even if each fresh attempt reveals its atom, only fresh types carry information about b. The law of the type conditional on not being the middle atom is fixed. KL per fresh observation is d(b₁||b₀)=O(Δ²). Additional endings on a saved type convey no further information. Conditional KL and data processing for the pass event require Ω(Δ⁻²) expected fresh attempts, hence at least that hard budget. This covers adaptive binary-lineage studies without external information about b.

**Takeaway.** The original per-flag lower bounds survive. The full count-based replay study has a cubic worst-case barrier. A signed multilevel test using the same conditional measurements is within logarithms of a general quadratic lower bound. This is a more precise optimality story than declaring replay globally optimal. No literature priority or practical gain of the multilevel version has been established.
