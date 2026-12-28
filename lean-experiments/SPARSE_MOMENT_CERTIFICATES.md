# How much could perfect proof repair buy with three or four audit calls?

Research note · 25 December 2026 · Companion to [the fixed-theorem theory](COST_AWARE_RESTART_THEORY.md) and [workload confidence bounds](WORKLOAD_RESTART_CERTIFICATES.md)

**Main findings.** A sharp workload-level bound exists for each specified observation design. It is the endpoint of an explicit compact moment problem. Even the old exclusive-success rate alone admits a strictly smaller bound under the exact suffix model, although the universal correction is tiny for rare events. A more consequential improvement comes from varying the sampling pattern across problems. Four calls spent the same way can leave a two-point decision unidentified forever. A mixture of four-call designs can resolve that example in the population. Some other ambiguities persist with any four-call binary design, and small statistical differences can require thousands of theorems.

All examples are constructed probability laws. The companion [arithmetic check](check_sparse_moment_examples.py) verifies the fractions and computes information lower bounds. This is a proposed derivation, with no empirical performance claim.

## 1. Scope and estimand

Draw a theorem T from the target workload. Fix a single cut, a horizon and a verifier. Let Q be the fresh failure probability for T and X the conditional failure probability of the original prefix. Under the unchanged base sampler,

$$
0\le Q,X\le1,\qquad E[X\mid T]=Q,\qquad E[X\mid Q]=Q.
$$

The original failure F has probability X given the prefix. At the retry decision assume the same budget buys one full restart or two independent suffixes of that original prefix. If one suffix costs exactly half a fresh draw, these choices cover all useful integer allocations at this cut. If prices differ, describe this as a comparison of two affordable plans only. Use deterministic charges or caps, preserve complete terminal states and the original conditional law. All independent audit draws must have the specified conditional distributions. Prefixes sampled afresh are independent given T.

The perfect selector knows Q and X but cannot see future outcomes. Its gain over restart, measured in **unconditional** coverage points, is

$$
G=E[1_F(Q-X^2)_+]=E[g(Q,X)],\qquad g(q,x)=x(q-x^2)_+ .
$$

It upper-bounds every selector of the same actions that sees the failure. It does not bound new error-conditioned decoders, additional cuts, or changed horizons. A positive lower bound for this oracle does not prove a learnable selector exists. For gain per failed original, divide by $E[Q]>0$ and include denominator uncertainty. Never put workload means inside the positive part.

For k restarts versus m suffixes replace the payoff by $x(q^k-x^m)_+$. The moment formulations below still apply, even if k or m exceeds the probe count. The closed-form inequalities and examples in this note use k=1 and m=2.

## 2. What the calls identify

Define $M_{ij}=E[Q^i X^j]$ and $\mu_j(T)=E[X^j\mid T]$ so $\mu_1=Q$. Record the **joint** binary outcomes and the randomized design label. Denote a fresh independent draw by R and a new suffix from the original prefix by S. The initial draw is included in every call count.

| Design | Population moments besides 1 |
|---|---|
| Original, then R and S on F (3 calls) | $M_{01},M_{11},M_{02},M_{12}$ |
| Original, then R, then S,S only if R fails (4 staged) | $M_{01},M_{11},M_{12},M_{13}$ if ordered outcomes or the first suffix result are kept |
| Original, then R,S,S on every F (4 full) | $M_{01},M_{11},M_{02},M_{12},M_{03},M_{13}$ |
| Randomized shapes up to 3 | $E[Q], E[Q^2], E[\mu_2], E[Q^3], E[Q\mu_2], E[\mu_3]$ |
| Randomized shapes up to 4 | All of the preceding plus $E[Q^4], E[Q^2\mu_2], E[Q\mu_3], E[\mu_2^2], E[\mu_4]$ |

For the first three rows a designated joint failure of the original, i fresh draws and j−1 sibling suffixes has probability $M_{ij}$. In the four-full row the second suffix can be omitted **after the first suffix passes** if one records the order. The first failure and double failure rates suffice by conditional exchangeability. Skipping both probes when R passes loses information. The staged four-call and full three-call designs are not nested.

A shape lists numbers of leaves sharing each independently sampled prefix on the same theorem. For example, 3+1 means the original, two sibling suffixes and a fresh draw. A 2+2 shape independently samples two prefixes and completes each twice. The two prefixes may coincide by chance. A 4 shape samples a single prefix and four independent endings. Under a strict four-call cap randomize over 4, 3+1, 2+2, 2+1+1 and 1+1+1+1 with positive probabilities independent of T. The three-call shapes are 3, 2+1 and 1+1+1. Every listed outcome law can be reconstructed by recording all leaves. Avoid dropping any needed outcomes without separately proving identification. These are caps on calls, not equal token costs across shapes.

**Completeness in the fixed-cut outcome model.** The probability of joint failure of designated leaves in blocks with multiplicities $\lambda=(\lambda_1,\dots,\lambda_s)$ is $E[\prod_i\mu_{\lambda_i}(T)]$. Inclusion-exclusion recovers every binary pattern. Conversely each such moment is a joint failure probability. Any outcome-only adaptive protocol that draws from a fresh prefix or repeats a saved one at this cut with at most four leaves has transcript probabilities that are sums of weighted fixed-pattern probabilities. Thus no such protocol reveals additional population functionals beyond the partition moments. The result assumes unobserved prefix qualities, independent draws within the specified blocks, and only binary verdicts plus lineage information. It does not cover matching observed text or hidden states, repeat experiments on the same identifiable theorem, or branching at multiple depths. The prefix law within T matters. In general $E[\mu_2^2]$ is not $E[X^2]^2$ or $E[X^4]$.

## 3. Exact sharp identification

Here sharp means the smallest bound valid for every latent workload consistent with the **population** cell probabilities. Statistical uncertainty is handled separately in Section 7.

### 3.1 Natural three- and four-call designs

Let $\phi(q,x)$ be the vector of the monomials in the relevant table row, m its measured mean and d its length. For a real function f let $\mathcal C_q f$ be the least concave majorant of $x\mapsto f(q,x)$ evaluated at $x=q$. Equivalently maximize the chord through $u\le q\le v$ at q, allowing the point mass at q. Then

$$
\boxed{U(m)=\inf_{\lambda\in\mathbb R^d}
\left\{\lambda^\top m+\max_{0\le q\le1}\mathcal C_q(g-\lambda^\top\phi)\right\}.}
$$

The lower endpoint is $-U_{-g}(m)$ with the indicated payoff replacement. This retains $E[X\mid Q]=Q$, which an unconstrained bivariate moment fit could lose. For each feasible m the identified set is the entire closed interval. The full four-call upper endpoint is at most the staged bound and at most the three-call endpoint. Infima need not be attained at boundary moments.

**Proof.** A theorem type is a distribution $\nu$ for X with mean q. For a fixed q and any linear combination of the payoff and observables, maximizing over $\nu$ is exactly the one-mean concave-envelope problem. A mixture over theorem types gives the compact convex hull of their moment and gain vectors. The upper boundary at m is the infimum of affine majorants by separation. This yields the formula. All types can be realized by sampling a prefix signal with law $\nu$ followed by a Bernoulli failure of that probability, using a fixed deterministic verifier applied to the resulting terminal symbol. Conversely every base model in scope induces such types. Finite mixtures suffice. The payoff and observables at fixed q are linear in $\nu$, so the hull is generated by two-point types. At an extreme optimizer with d moment equalities at most d+1 types suffice, counting normalization. This follows by reducing any finite representation on linearly dependent constraint columns. One can first obtain a representation with d+2 types by Carathéodory. Thus at most five types suffice for the natural three-call design and seven for full four. Sharpness is over arbitrary latent signal models, not a claim that one particular Lean model realizes every extremizer.

### 3.2 Strongest binary design with four calls

Use all eleven partition moments. The theorem-level vector is

$$
\Phi(\nu)=(q,q^2,\mu_2,q^3,q\mu_2,\mu_3,q^4,q^2\mu_2,q\mu_3,\mu_2^2,\mu_4).
$$

Let $J(\nu)=\int g(q,x)d\nu(x)$. Replace the inner maximum above by $\max_\nu[J(\nu)-\lambda^\top\Phi(\nu)]$. This is sharp by the same convex hull argument. In this case the inner optimization can be restricted to **at most three prefix values per theorem type**. Fix q and $\mu_2$. Every remaining term, including J, is linear or constant in the law of X. A maximizer under normalization, mean and second moment constraints has an extreme representative on at most three points. For a direct proof split any support of size greater than three into four positive-mass pieces and perturb their weights preserving those three constraints, contradicting extremality. Applying separation to every linear direction shows the full hull is generated by these types. At most twelve types suffice at an optimum. For all three-call shapes the corresponding maximum uses two prefix values per type and at most seven types.

**Certified computation.** Optimize the dual on development data. To validate a candidate intercept and slopes, check the inequality for every type with two or three atoms, with weights on the simplex and $q=\sum_i p_ix_i$. Split on the signs of $q-x_i^2$. Within each piece the inequality is polynomial. Outward-rounded interval bounds with subdivision or a verified polynomial nonnegativity certificate can supply an upper bound. Add any remaining rigorous residual to the intercept. A numerical grid by itself underestimates the inner supremum. Feasible primal mixtures give lower bounds on the maximum. Report the gap. Section 7 implements a convergent upper relaxation.

### 3.3 General call cap

For any cap L at a single cut, the same argument gives all products of conditional moments indexed by integer partitions of totals 1 through L. Randomizing over partitions of L suffices since smaller totals can be read from subsets. Write $s=\lfloor L/2\rfloor$ for $L\ge2$. After fixing the first s conditional moments, each partition product is affine in the remaining moments. Indeed two factors of order greater than s would exceed the call cap. Since the fixed moments include q, the oracle objective is linear in the remaining conditional law too. Thus for a sharp endpoint one needs at most s+1 prefix values per theorem type and at most one more theorem type than the number of measured moments. These are upper bounds on supporting atoms. They do not guarantee point identification, efficient estimation or optimal allocation of sample counts across partitions. The supplied implementation covers caps three and four.

## 4. Analytic certificates without a solver

### A strict correction to the old event bound

With independent retry streams the exclusive-success probability is $\pi=E[w]$ with $w=QX(1-X^2)$. The pointwise slack is

$$
s=w-g=\min\{w,(1-Q)X^3\}.
$$

Under the unchanged conditional sampler,

$$
\boxed{G\le \pi-4\pi^3,\qquad 0\le\pi\le1/4.}
$$

**Proof.** Conditional Jensen gives $E[w\mid Q=q]\le q^2(1-q^2)\le1/4$. Define $V=w^{3/2}/\sqrt s$, zero when w vanishes. Almost surely $s>0$ when $w>0$ since $Q=1$ forces $X=1$. When $s=w$, $V=w\le 2q(1-x)$. On the other branch $V=q^{3/2}(1-x^2)^{3/2}/\sqrt{1-q}$. Since $\sqrt{1-x}(1+x)^{3/2}\le3\sqrt3/4$,

$$
E[V\mid Q=q]\le\max\{2q(1-q),(3\sqrt3/4)q^{3/2}\sqrt{1-q}\}\le1/2 .
$$

The larger coefficient is taken before averaging the common factor $1-X$. Hölder applied to $w=s^{1/3}V^{2/3}$ gives $E[s]\ge4\pi^3$. The coefficient is a sufficient constant. The **order** cannot improve using only $\pi$ near zero. Take $q=1/2$ and put mass $1/[2(1-\epsilon)]$ at $X=\epsilon$ and the rest at one. For small positive $\epsilon$, $\pi=\epsilon(1+\epsilon)/4$ and $E[s]=\epsilon^3/[4(1-\epsilon)]$. Thus slack can be of cubic order. At $\pi=0.02$ the universal correction is only 0.0032 percentage points. For independent theorem draws a one-sided exact binomial upper limit for $\pi$, clipped at 1/4, may be transformed directly since the displayed function is increasing there. Do not apply this correction to arbitrary couplings or modified prompts.

### A moment correction from observing suffixes after restart success

Set

$$
B=E[(1-Q)X^2(1-X)],\quad
D=E[(1-Q)X(1-X)^2]+\tfrac{1}{4} E[(1-Q)^2].
$$

The natural full four-call design measures both. The last term uses $E[Q]=M_{01}$ and $E[Q^2]=M_{11}$. Then

$$
G\le\pi-B^2/D
$$

with zero correction when D=0. Write $b=(1-q)x^2(1-x)$. On $s=(1-q)x^3$, $b^2/s=(1-q)x(1-x)^2$. On $s=w$, $b^2/s=(1-q)^2 x^3(1-x)/(q(1+x))$. Use $x^2(1-x)/(1+x)\le1/4$ and $E[X\mid Q]=Q$ to bound the latter in expectation. Set zero ratios to zero on null contributions. Cauchy–Schwarz gives $B^2\le D E[s]$. Equivalently $G\le\pi-2tB+t^2D$ for every fixed t. That affine version avoids division by a noisy small number. A t chosen on development data can be used on independent confirmation data. No guarantee that this correction always beats the cubic one.

### A three-call comparison and a four-call dispersion certificate

For the natural three-call design let $e=E[QX(1-X)]$ and $d=E[Q^2]$. By Cauchy–Schwarz,

$$
G\le \pi=2e-E[QX(1-X)^2]\le 2e-e^2/d,
$$

with zero if d vanishes. This recovers the earlier sparse bound. The exact three-call optimization can improve it.

Full four-call data also give a useful diagnostic when conditional quantities concentrate. Write $p=E[Q]$, $a=E[X^2]/p$ and $V_Q=E[Q^2]-p^2$ for $p>0$. Then,

$$
G\le \sqrt{E[X^2]V_Q} + p(p-a^2)_+ + 2p\sqrt{E[X^3]/p-a^2}.
$$

Split $Q-X^2$ at $p-a^2$, bound $|X^2-a^2|\le2|X-a|$ and apply Cauchy–Schwarz under the original and failure-conditioned laws. The bound is exact at zero if Q is constant and X is constant among failures with $a^2\ge p$. A finite sample cannot simply plug in zero estimated variances.

## 5. What the fourth generation buys

All examples specify X **among original failures**. For fixed q and failed-prefix weights $w_i$ at $x_i>0$, take unconditional mass $qw_i/x_i$ at each point and put the rest at zero. This is valid if those masses sum to at most one. Thus $E[X^j]=q E[X^{j-1}\mid F]$ for $j\ge1$.

### Example 1. Full four-call moments close the gap

Let $q=1/2$ and $X=3/4$ on all failures. The exclusive-success bound is $7/64$ (10.94 percentage points). Full four-call measurements imply $E[Q^2]=E[Q]^2$ and $E[X^3]/p=(E[X^2]/p)^2$. They force Q to be constant and X to be constant on failures. The sharp oracle bound is **zero**. The natural three-call design cannot do this. At the same q, X equal to 1/4 with probability 1/3 and one otherwise among failures matches the three-call measurements and gives $G=7/96$, or 7.29 workload points. A randomized 3 shape can also recover $E[X^3]$ if fresh replication is measured on other independent theorems.

### Example 2. Identical full four-call observations, different answers to a two-point claim

Let every theorem have $q=9/16$. Consider two populations.

| Population | X among failures | Probabilities | Workload gain G |
|---|---|---|---:|
| A | 3/4, 1 | 4/5, 1/5 | 0 |
| B | 2/3, 7/8 | 9/25, 16/25 | 153/6400 = 2.390625 pp |

Both have $E[X\mid F]=4/5$ and $E[X^2\mid F]=13/20$. All three-call shapes and the full four-call 3+1 design have identical laws. Both have $\pi=567/5120$, or 11.07 points. Even infinite independent theorems in those designs cannot certify A at two points while controlling false certifications in B. The conditional third moments differ, 43/80 versus 257/480.

**How a design change resolves A.** Randomize between a design measuring $E[Q^2]$ and four siblings measuring $E[X^j]$ through degree four. The former forces Q constant. In A the latter gives

$$
E[X(1-X)(X-3/4)^2]=0.
$$

The nonnegative integrand implies $X\in\{0,3/4,1\}$ almost surely. Thus no failed original can benefit and the sharp population upper bound is zero. No theorem needs more than four calls. The more informative design changes the number and type of measured moments without increasing the call cap.

### Example 3. Even all four-call shapes can leave an irreducible gap

Take $q=1/4$. One population has X at $1/2,7/8$ with probabilities $5/9,4/9$ among failures. Another has X at $1/4,5/8,1$ with probabilities $2/27,20/27,5/27$. Both conditional moment triples are $(2/3,23/48,47/128)$. All unconditional moments through order four agree, and every theorem is of the same type within each population. All partition moments therefore agree. The gains are zero and $1/288$ (0.3472 workload points). No binary-only protocol in scope can uniformly close this gap. This is a lower bound on worst-case ambiguity, not the largest possible gap.

## 6. Statistical difficulty even when the population decision is identified

For Example 2 only a four-sibling block can distinguish A and B. In a fully observed block the four-failure-count probabilities, ordered from zero to four failures, are

| A | B |
|---:|---:|
| 0.289843750 | 0.288671875 |
| 0.028125000 | 0.032812500 |
| 0.126562500 | 0.119531250 |
| 0.253125000 | 0.257812500 |
| 0.302343750 | 0.301171875 |

The per-theorem KL divergence from A to B is approximately 0.00060240054 nats. Even an adaptive outcome-only protocol with four draws in the stated single-cut model cannot have larger divergence for this pair. Simulate its first prefix from the full block, revealing only the requested number of outcomes. If the protocol ever creates another prefix, at most three draws remain for all other blocks, whose joint distribution is identical in A and B and independent of the first block for these homogeneous theorem types. This is a common random transformation of the four-sibling experiment. Apply data processing.

Suppose a method certifies a two-point margin with probability at least 0.8 under A and at most 0.05 under B. Data processing to this decision implies

$$
N \, D_{KL}(P_A\Vert P_B)\ge \operatorname{kl}(0.8\Vert0.05).
$$

Consequently at least **3,165 independent theorems** are needed even in the most informative four-call experiment for this pair. For a protocol that stops on original success and otherwise uses up to three siblings the corresponding lower bound is **8,516**. These are necessary counts, not sample-size prescriptions. In the latter case data processing uses a block censored at original success. Other prefixes reached after a failure still have common conditional laws. A random mix of shapes can require more. These conclusions concern binary verdicts only. Richer observations can change the information bound.

## 7. Computing a valid upper certificate

The [Python solver](sparse_moment_bounds.py) implements a Bernstein polynomial relaxation for the one-restart versus two-suffix comparison. Use SciPy and NumPy. Run the constructed arithmetic checks with `python3 -B check_sparse_moment_examples.py`. No corpus, model or verifier is needed.

For a type with at most r atoms, write p for their weights, x for their failure probabilities, and $q=\sum_i p_i x_i$. Its oracle gain is the maximum over all subsets A of the polynomials

$$
\sum_{i\in A}p_i(qx_i-x_i^3).
$$

To prove an affine moment score dominates the gain on every type, require its Bernstein coefficients to dominate the coefficients for every subset. This suffices because the Bernstein basis is nonnegative and sums to one. Use degree n on the simplex of weights and degree n on each atom coordinate. At weight index w summing to n and atom indices y, a monomial $p^a x^b$ has coefficient

$$
\frac{\prod_i(w_i)_{a_i}}{(n)_{\sum_i a_i}}\prod_i\frac{(y_i)_{b_i}}{(n)_{b_i}},
$$

where parentheses denote falling factorials. This follows from multinomial and binomial factorial moments. Taking all subsets is equivalent to adding just the positive atom contributions at each coefficient. The program uses integer scaling, gets slope suggestions from a floating-point linear program, rounds them to rational values, and recomputes the necessary intercept by exact integer maximization over all coefficient constraints. The numerical optimizer need not be exact for the resulting inequality to be valid. It is essential that the supplied moment box contain the truth.

For any fixed slopes, the polynomial coefficients differ uniformly from the polynomial values at the corresponding lattice points by $O(1/n)$, by the falling-factorial formula. Thus for any tolerance, take slopes within that tolerance of the sharp dual, raise the intercept slightly, and increase n. This proves convergence of the ideal hierarchy to the sharp population endpoint. The implemented finite degree, finite slope precision and numerical optimization may leave a gap. The number of rows before symmetry reduction grows as $O(n^{2r-1})$. The eleven-moment version is more expensive than the natural audit designs.

Example 1 with exact full four-call moments is reproducible as follows.

```python
from fractions import Fraction as F
from sparse_moment_bounds import upper_bound

q, x = F(1, 2), F(3, 4)
moments = {"1": q, "11": q*q, "2": q*x, "21": q*q*x,
           "3": q*x*x, "31": q*q*x*x}
upper, intercept, slopes = upper_bound(moments, degree=24)
print(float(upper))
```

On this analytic input the returned affine certificate is 0.0186611, versus 0.109375 for exclusive success. At degree 8 it was 0.0438851. The exact population endpoint is zero. These are solver checks, not sampled evidence. With the same constructed workload, no valid natural three-call certificate can go below 0.0729166 given the counterexample.

## 8. Finite-sample inference

**Simple safe option.** Use one independent sampling unit per theorem from the target distribution. In a randomized design, condition on shape counts. For each required key identify a prespecified set of leaves whose joint failure indicators average to that moment. Compute simultaneous two-sided binomial confidence intervals for the moments, for example allocating total error α over the keys by Bonferroni. Keep the original in the denominator. An early stop is allowed when that joint event is already determined. Do not count different subsets from the same theorem as independent trials. For fixed strata use separate regions and workload weights. With no data use [0,1].

Pass intervals as pairs of outward-rounded rational endpoints to the solver. Its objective uses the upper endpoint for positive slopes and the lower endpoint for negative slopes. Since the region is simultaneous, choosing slopes after seeing it is allowed. The solver does not establish that the input region is statistically valid. Infeasibility or contradictory cell counts must never be treated as a certificate. A point-estimate vector generally is not even feasible. If comparing multiple statistical certificates and reporting the smallest, use joint error control.

**More powerful option.** Use the actual finite transcript categories. Any certified affine score can be expressed as the expectation of one scalar score Z per independent theorem by writing each moment as the mean of its joint indicator. With randomized shapes, use fixed inverse assignment weights or a stratified estimator. If Z was frozen on development data and $E[Z]\ge G$, then under the null $G\ge\delta$ the nonnegative factor

$$
1+\eta(\delta-Z),\qquad 0\le\eta\le 1/(Z_{\max}-\delta)
$$

has expectation at most one when $Z_{\max}>\delta$. Multiply across independent units and reject at $1/\alpha$. A predictable choice of score and bet based solely on past units also works for iid draws with fixed workload and fresh independent random assignments. Avoid inverse weights for very rare shapes. Very large slopes give poor power even if their population endpoint is tight. The product test is a proposed implementation path, not part of the supplied solver.

**Decision rule.** Subject to an adequately justified margin, lead with the interval for the best possible adaptive gain, including the cases left unresolved. A large upper limit does not establish that a deployed repair model helps. Comparing against the old binary test at equal actual cost and confidence is mandatory for an empirical claim of improvement. More moments can tighten the population set while hurting finite-sample power.

## 9. Scientific positioning

The [prior review](RESTART_NOVELTY_REVIEW.md) explains the older restart and tree results. In this extension the closest mathematical precedents include [fixed-rollout pass@k identification](https://arxiv.org/abs/2609.09245), [two-moment vote curves](https://arxiv.org/abs/2605.03379), [optimal moment inequalities](https://doi.org/10.1137/S1052623401399903), and [bounds on the value of individualization](https://arxiv.org/abs/2211.00163). The last compares individualized decisions using trial summaries. The oracle here maximizes conditional success probabilities before retry randomness, not realized future outcomes. The statistical test uses standard [betting for bounded means](https://arxiv.org/abs/2010.09686). Do not claim general moment duality, Bernstein positivity, information testing or oracle bounding as new.

The best candidate contribution is the connection between shared-prefix audit design and identification of the value of adaptive inference. The examples separate population ambiguity from finite-sample difficulty. A broader paper should extend the design characterization to arbitrary call budgets or multiple depths, report verified approximation error, and compare to a deeply replicated independent reference subset with uncertainty. For an NLP-centered paper demonstrate the phenomenon in free-form model behavior, ideally Lean and executable code repair, and show how the audit changes a practical compute-allocation decision. State when token feedback or altered sampling invalidates the structural bounds. No priority or acceptance claim follows from this targeted review.
