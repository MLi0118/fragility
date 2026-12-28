# A certificate from all the outcomes of a triggered audit

These are new derivations for this study, without external mathematical review. [Code](theory.py) · [Score optimizer](optimize.py) · [Checks](test_theory.py) · [Original walk](../design2/THEORY.md)

## Model

One draw chooses an iid statement with replacement and a prefix at token 128 of an original 256-token attempt. Given that statement, fresh attempts fail independently with probability $q$. Given the statement and saved prefix, all its endings including the original's ending fail independently with probability $x$, independently of new fresh attempts. Hence $E[X\mid\mathrm{statement}]=q$. Use a fixed decoder, reset rule and endpoint, absorbing terminal prefixes. Set $p=q(1-x^2)$ and $d=(1-q)x^2$. After an original failure an oracle knowing the probabilities chooses one fresh attempt or two independent endings. Its absolute gain over always restarting, across the workload, is $G=E[X(q-X^2)_+]$. The measurement budget may exceed the decision budget.

The development screen observes four endings at a common prefix and one fresh reference. Let $J$ be the number of failed endings. Use the **full** trigger if $J=1,2,3$ and the reference failed. For the **thin** version additionally toss a fair acceptance coin on $J=1$. The latter has trigger probability $2xp$. The reference may be omitted if the trigger is already impossible. On a trigger take $t$ extra independent comparisons, each with one fresh and two endings. This section assumes all $t$ comparisons are complete even after a walk clears. Censoring is handled below.

## 1. A bounded upper estimate that improves on replay in expectation

Use potential samples even for the draws that stop early. There are $m=t+1$ fresh and $M=2t+4$ same-prefix ending opportunities. Let $K,H$ count their failures, including the screen. Conditional on $x,q$ they are independent binomials of sizes $m,M$. Define

$$D_{kh}=2\left(\frac{k h}{m M}-\frac{\binom h3}{\binom M3}\right).$$

Given $K=k,H=h$, the conditional probability of the chosen trigger is

$$V_{kh}^{\rm full}=\frac{k}{m}\left(1-\frac{\binom h4+\binom{M-h}4}{\binom M4}\right),\qquad
V_{kh}^{\rm thin}=\frac{2k}{m}\left(\frac hM-\frac{\binom h3}{\binom M3}\right).$$

The second identity follows by regarding four endings in uniform order. Twice the probability the first fails and the next two do not both fail gives weights $(0,1/2,1,1,0)$ for $J=0,\ldots,4$.

**Theorem.** Output zero off trigger and $Y=(D_{KH})_+/V_{KH}$ on trigger (use zero for undefined cells). For either trigger $0\le Y\le 1$, and

$$2G\ \le\ E Y\ \le\ P(\text{binary doubling gate and no clearance through }t).$$

Both comparisons also hold at fixed $x,q$ with $G$ replaced by $x(q-x^2)_+$. They are comparisons in expectation. They do not imply a universal finite-budget power ordering.

**Proof.** Conditional on totals, all orders of the ending and fresh indicators are uniform. Direct algebra gives $(D_{kh})_+\le V^{\rm thin}_{kh}\le V^{\rm full}_{kh}$. Conditioning on totals cancels the trigger probability, so $E Y=E[(D_{KH})_+]$ where the positive part is applied **before averaging**. The factorial moments give $E[D_{KH}\mid x,q]=2x(q-x^2)$, which proves the lower inequality by convexity.

For the second inequality let $X_0$ be the first ending failure indicator, and make $m$ comparison pairs from the next $2m$ endings, leaving one unused. Let $S_m$ be the sum of fresh failure minus the indicator both endings fail, over these comparisons. Twice the conditional expectation of $X_0$ times the indicator that **all** partial sums are strictly positive is the conditional probability of the doubling gate and survival. Indeed the first comparison must have a fresh failure and a pair success, and averaging over the first four endings gives the gate's conditional weights without changing the later comparisons. By the cycle lemma the strict-survival probability given an exchangeable increment multiset is $(S_m)_+/m$. This applies also to zero increments because the increments are integers bounded above by one. Conditional on the totals and $X_0$ the comparison increments are exchangeable. Thus the conditional ordered survival coefficient is $2E[X_0(S_m)_+/m\mid K,H]$. Moving the positive part outside this conditional average gives precisely $(D_{KH})_+$ as a lower bound. This proves the claim.

The proof also gives a variance statement for complete scores. The conditional mean of $Y$ on the trigger, given totals, is no greater than the conditional mean of the ordered binary success statistic on that same trigger, including the thinning coin if necessary. Consequently every nondecreasing convex loss of $Y$ has no larger expectation than the same loss of that binary indicator. This is an increasing convex order, not automatically a variance comparison at different means.

**Scope of optimality.** In the product-binomial experiment the conditional mean given totals of any universally unbiased estimator of the signed polynomial $2x(q-x^2)$ must equal $D$ by uniqueness of Bernstein coefficients. Applying the positive part after conditioning minimizes the expected positive part among such unbiased constructions. At this same degree, the constraints $0\le V y\le V$ and $V y\ge D$ coefficient by coefficient have the smallest feasible solution $y=D_+/V$. Polynomial nonnegativity can hold without coefficientwise nonnegativity, motivating the next construction.

## 2. Tighter scores by linear programming with a rational certificate

Write $B_{d,i}$ for a binomial mass of degree $d$. A table $y_{kh}\in[0,1]$ used only on triggers is valid if

$$\sum_{k,h} B_{m,k}(q)B_{M,h}(x)(V_{kh} y_{kh}-D_{kh})\ge0\quad\text{for all }q,x\in[0,1].$$

Indeed its mean then dominates the signed contrast and is nonnegative, hence dominates its positive part. This avoids estimating a latent workload for validity. Require the coefficients of this polynomial **at higher degrees** $rm,rM$ to be nonnegative. For $u=m,M$ define

$$A^{u}_{jk}=\frac{\binom jk\binom{ru-j}{u-k}}{\binom{ru}u}.$$

The coefficient matrix is $A^m (V\odot y-D)(A^M)^\top$, by subsampling the original $u$ observations from $ru$ exchangeable observations. Each entry must be nonnegative. This is a finite system of linear inequalities. Increasing the degrees preserves feasibility by further degree elevation. No additional observations are needed. Numerical LP feasibility alone is insufficient. Round and repair the table, clear the common denominators, then test the full matrix using integer arithmetic. The checks apply to the saved tables only.

The objective uses historical flagged-prefix examples with smoothed failure rates and an added broad grid. For a hypothetical population with flagged-conditional weights, divide by $2xq(1-x^2)$ to obtain relative prior weights before flagging. Combine 60% historical DeepSeek, 20% historical Goedel, and 20% uniform grid **in the flagged population**. Minimize expected $y-\lambda\min(y,1-y)$ on triggers with the implied weights. This piecewise-linear loss rewards smaller means and, at fixed mean, less variance after ternary rounding. The shape and prior affect power, never the coefficient proof. Neither the solver nor this prior certifies minimax optimality. These optimized tables need not beat ordered replay for every law.

## 3. Finite-sample tests for the new score

For a binary test round each $y$ independently to one with probability $y$, zero otherwise. The count is binomial at parameter $E Y\ge2G$. A fixed lower-tail test gives an immediate finite-sample certificate. Instead use adjacent stochastic rounding to $Z\in\{0,1/2,1\}$ with probabilities

$$P(Z=1\mid y)=(2y-1)_+,\quad P(Z=1/2\mid y)=2\min(y,1-y).$$

This preserves the mean and is monotone using the same uniform ticket. Write $W,H'$ for counts of ones and halves over $N$ independent draws. Choose fixed integers $a\ge b>0$ and certify when $aW+bH'\le c$. The pricing of half scores can reflect their lower variance. No normal approximation is needed.

**Theorem.** For $G\ge g_0$ put $\tau=2g_0\le1/2$. A finite upper bound on the probability of certification is

$$\max_{0\le j\le N}P\{a\,\mathrm{Bin}(N-j,\tau)+b\,\mathrm{Bin}(j,2\tau)\le c\},$$

with independent terms. This controls every nuisance distribution. In particular for $g_0=.02$ all these probabilities can be compared exactly with $1/20$ using denominator $25^N$.

**Proof.** The test is nonincreasing in each rounded observation. Thin all nonzero observations independently until the mean is exactly $\tau$. At that boundary every law is a mixture of a unit Bernoulli at $\tau$ and a half-unit Bernoulli at $2\tau$. The mixing weight is the mass of halves divided by $2\tau$. Conditional on $j$ draws from the second component we obtain the expression above. The exact relaxed supremum before bounding is the maximum over the mixture weight of the Bernstein polynomial having these probabilities as coefficients. The maximum coefficient suffices. This is an exact-arithmetic size guarantee, potentially conservative. Inverting the nondecreasing-in-margin score evidence (the bound decreases as the proposed null margin increases) gives a one-sided upper endpoint.

For an unresolved required verdict charge the draw at the highest score, or compute an upper envelope over all possible completions under one ticket. Replacing missing scores by one and abstaining on hard-cap failure cannot increase false certification relative to the ideal hypothetical ordered sample. Other tapes must be unchanged. A failed sampler integrity check voids the analysis. Freeze table, sample size, margin, endpoint, trigger, thresholds and randomization independently of confirmation. Results for alternatives are descriptive.

## 4. A lower counterpart

Reserve the first ending failure $X_0$, one fresh failure $B_1$ and two other ending failures $X_1,X_2$. Let $I$ choose branching if the remaining fresh failure fraction strictly exceeds the remaining unbiased pair failure fraction. For $t\ge1$, condition $2X_0(B_1-X_1 X_2)I$ on the totals. Its expectation equals $2x(q-x^2)P(I=1\mid x,q)$, bounded above by $2x(q-x^2)_+$. The coefficient vanishes if triggering is impossible. Divide by $V$ on the trigger to retain its expectation and use zero otherwise. The score is signed. Lower and upper sample averages are not confidence endpoints. In particular, this construction cannot be used as another upper test.

[Exact checks](theory.log) enumerate all full binary outcome strings through depth three, check the comparison inequalities on every count cell through the listed depths up to 32, and verify example trinomial cutoffs. [Synthetic checks](synthetic.csv) provide separate numerical calculations on earlier planning distributions.

## 5. A finite-budget power guarantee

The size result needs neither cost independence nor an iid assumption on physical interruptions when failures only inflate the ideal score and do not affect other ideal outcomes. A **power** statement needs more. Suppose potential charged draws, including any missingness treatment, are iid and the run completes whenever its total output allowance fits. At depth eight let $r$ be the probability that the screen requires a fresh reference and $f$ the probability that it triggers comparisons. Suppose $r\le .12$, $f\le .05$ and $E[Y]/2\le g_1$ for the selected score including the missingness charge. The numbers .12 and .05 are explicit planning assumptions. No inference that these bounds hold follows from using them here.

For an even sample size $n$ and budget $B$, let $C_j(p)$ denote the conditional binomial convolution in Section 3 with $N=n$, mean $p$ and the chosen critical value. Then

$$P(\text{certify})\ \ge\ \min_{0\le j\le n} C_j(2g_1)\ -\ P\{2.5n + \textstyle\sum_{i=1}^n U_i > B\},$$

where independent $U_i$ take $0,1,17$ with probabilities $.88,.07,.05$.

**Proof.** Increase each rounded score to one with an independent probability chosen to bring its mean up to $2g_1$ (when necessary). The rule is monotone and a mixture average is at least its smallest coefficient. A draw spends 2.5 plus zero for an unmixed screen, one for a reference alone, or 17 for a reference and eight comparisons. The two upper-tail probabilities of this extra charge are bounded by .12 and .05, so the displayed sum dominates the true charge stochastically. Subtract the overflow probability using the union bound, regardless of the association between outcomes and cost. This gives a guarantee uniform over the specified class. There is no universal high power at a given $G$ without control of estimation bias or the score law.

For integer arithmetic let $a_j$ be the coefficient of $z^j$ in $(88+7z+5z^{17})^n$. Logarithmic differentiation gives $a_0=88^n$ and $88j a_j=7(n+1-j)a_{j-1}+5(17(n+1)-j)a_{j-17}$ with negative indices zero. Dividing the accumulated coefficients through the budget by $100^n$ gives the probability of fitting. [Exact checks](exact_power.py) verify the following lower bounds with all rounding downward.

| Sample | Allowance | Assumed score mean divided by two | Certified power floor |
|---:|---:|---:|---:|
| 600 | 2,273 | 1.000 pp | 83.66% |
| 960 | 3,561 | 1.250 pp | 80.49% |
| 1,680 | 6,109 | 1.375 pp | 80.91% |
| 1,680 | 6,800 | 1.375 pp | 81.90% |

[Verified values](exact_power.log) · [Numerical sensitivity over a larger grid](requirements.csv)

## 6. Early termination without changing any ticket

Fix a ticket. At every intermediate count pair enumerate the rectangular set of count pairs still attainable at depth $t$. If the minimum and maximum table entries in this rectangle have the same rounded value under that ticket, monotonicity of the rounding map proves that every completion yields exactly that value. The remaining observations for this draw can be omitted. Any unresolved observed call can instead be charged as one. The equivalence holds pathwise on resolved streams for any adaptive order of revealing observations, even if the table itself is nonmonotonic. On the confirmation ledger, offline replay would reduce 5,446 to 5,387.5 units if fresh first or 5,375.5 if endings first. Savings are modest. [Paired analysis](paired.py)

## 7. Interpreting the two improvements

At the same complete depth, the expected positive-part score improves on ordered replay by Jensen's inequality. At fixed $x,q$, its excess over $2x(q-x^2)_+$ is at most $\tfrac12\sqrt{\operatorname{Var}(D_{KH}\mid q,x)}$. Indeed $z_+=(z+|z|)/2$ and the triangle and Cauchy–Schwarz inequalities give the result. This can be computed exactly from the binomial sums. The degree-elevated table can improve efficiency under a chosen prior, but its validity follows separately and this bias comparison is specific to the closed form. Neither argument accounts for the savings from ending a walk early. A controlled comparison must include adaptive counting.

The lower score in Section 4 can take negative values. For the reported finite depths the code checks every count cell has absolute score at most four. The descriptive signed calculation pessimistically uses −4 for unknowns. Clipping a signed lower score at zero can destroy the lower guarantee and its clipped mean is never used for inference.
