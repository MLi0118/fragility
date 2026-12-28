# Finite-sample certification from nested replay

[Results](REPORT.md) · [Reproduction](README.md) · [Gate and walk](../THEORY.md) · [Earlier rates](../audit/COMPLEXITY.md)

These are research proofs for this project. Exact arithmetic checks below validate numerical inequalities for saved tests. They do not verify the sampling assumptions.

## Estimand and data model

Draw a theorem with replacement from a fixed workload. A fresh 256-token attempt fails with conditional probability $q$. Saving its prefix at 128 gives an ending failure probability $x$. Assume $E[X\mid\text{theorem}]=q$, a common decoder and binary endpoint, independent draws, and independent identically distributed future endings given the theorem and saved prefix. Each new fresh attempt is independent given the theorem. All study randomness including decision tickets is independent of future streams. Absorption must be handled consistently.

After original failure an oracle knowing the probabilities chooses one fresh attempt or two independent endings of that prefix. Its **unconditional** advantage over always restarting is

$$G=E[X(q-X^2)_+].$$

We test $H_0:G\ge .02$ against $G<.02$ at size .05. This is a single fixed comparison. No search over cuts, adaptive verifier feedback, general tree policies or simultaneous model selection is covered.

One attempt costs 1 and an extra ending costs 1/2. Use the [doubling gate](../THEORY.md) on each draw. Start with two endings including the original. On two failures require a success in the next two. On two successes require failure in the third. On a split accept with probability half, otherwise require a failure in the next two. Stop each requirement as soon as met. If accepted require a fresh failure. The resulting conditional flag probability is $2xp$, where $p=q(1-x^2)$. Replay that same prefix from lead one with iid increments equal to fresh failure minus the indicator that both endings fail. Skip the second ending after success. The up and down probabilities are $p$ and $d=(1-q)x^2$. Absorb at zero. Removing holds, the chance to reach $K$ before zero is $1/\sum_{i=0}^{K-1}(d/p)^i$ for $p>0$. Letting $K$ grow gives survival forever $(1-d/p)_+$. At $p=0$ the gate never fires. Thus the unconditional permanent flag probability is exactly $2G$.

## A. Two levels with selective follow-up

Precommit to $N$, budget $B$, a coarse lead cap $K$, comparison limit $L$, a fine horizon and a table of randomized actions. Use separate tuning data. Process every gate and continue each flag to zero, $K$, or $L$ extra comparisons, whichever comes first. For $K=1,L=0$ the gate alone is the screen. If the coarse study overruns, abstain. Let $S$ count coarse survivors.

1. Look up $S=s$ only. Use a single independent uniform ticket to choose action $(m,c)$ with probability $w_{smc}$ from the table. Unassigned mass means inconclusive. Action $(0,0)$ certifies immediately.
2. Take the first $m$ survivors in original draw order. Their membership must not depend on leads, costs, verifier timing or any features. Within that subset replay the smallest positive lead first, breaking ties by draw order. Continue the same walk. In the simulations each survivor has up to a million more steps, greater than any studied total budget.
3. Certify on observing at least $c$ selected survivors clear before exhausting the budget. Otherwise abstain. A step beyond budget earns no clearance. Operationally stop before paying for an unaffordable call.

Let $U,V$ be potential coarse and final retention flags under completed follow-up on each draw. Write $u=EU,v=EV$. Then $V\le U$ and $2G\le v\le u$. Without cost truncation, $S\sim\mathrm{Bin}(N,u)$ and conditional on $s,m$ the number $A$ of selected clearances is $\mathrm{Bin}(m,1-v/u)$ when $u>0$. This follows by conditioning on the entire vector of coarse indicators. The completed statistic $(s/N)(1-A/m)/2$ for positive $m$ illustrates the correction from the second level. The test below avoids estimating a standard error or extrapolating an incomplete sample.

### Theorem 1. Exact size curve and finite linear constraints

Put $\tau=.04$. For a fixed table of upper-tail clearance decisions the sharp supremum of pass probability over **all iid nested binary pairs** with $v\ge\tau$, ignoring cost truncation, is

$$\max_{\tau\le u\le1}\ \sum_{s=0}^N b(s;N,u)
\sum_{m,c} w_{smc}\Pr\{\mathrm{Bin}(m,1-\tau/u)\ge c\},$$

where $b$ is binomial mass. Indeed the hardest $v$ at each $u$ is $\tau$ by monotonicity in the clearance probability. Each pair $(u,\tau)$ is realized by probabilities $1-u,u-\tau,\tau$ on $(0,0),(1,0),(1,1)$. In a real replay law the feasible set may be smaller. Budget-capped success implies completed success on the same tapes and ticket even when cost and outcome are dependent.

For $j=0,\ldots,N$ define

$$\beta_j=\sum_{s=j}^N b(s-j;N-j,\tau)
\sum_{m,c} w_{smc}\sum_{k=0}^j b(k;j,1-\tau)
\Pr\{\mathrm{Hypergeom}(s,k,m)\ge c\}.$$

Here the hypergeometric draw chooses $m$ from $s$ containing $k$ clearances, with the empty sample deterministic. At the worst boundary generate two independent bits on each draw, a mark of probability $z=(u-\tau)/(1-\tau)$ and a fine flag of probability $\tau$. The coarse flag is their OR. Conditional on $j$ marks, $S=j+\mathrm{Bin}(N-j,\tau)$ and independently the number of clearances is $\mathrm{Bin}(j,1-\tau)$. Given these totals, exchangeability places the clearances uniformly among the $s$ survivors. Consequently the exact curve is

$$P(z)=\sum_{j=0}^N b(j;N,z)\beta_j\le \max_j\beta_j.$$

Thus $\beta_j\le .05$ for all $j$ suffices at every sample size. No grid over possible workloads is needed for validity. The exact maximum for a fixed table can alternatively be bracketed by polynomial subdivision. Bounding coefficients is sufficient and can constrain power. A near-tight size bound on a given table does not imply optimal power of that table.

### Optimization and verification

For each candidate $N,K,L$ simulate independent development studies and record the cost-limited clearance count for each allowed survivor prefix. Maximize the empirical average chance of certifying, linear in $w$, under nonnegative weights, row sums at most one and all $\beta_j\le .04999$. The solver uses the equivalent order of drawing marked jobs by hypergeometric sampling then thinning with probability .96. The allowed lengths are floors of $s$ times 0, .10, .20, .333, .45, .55, .65, .75, .85, .93, 1. Include all $c=1,\ldots,m$ and $(0,0)$. Omit unobserved rows, rows above 170, actions of zero training benefit and actions dominated at equal training benefit by a larger $c$ at the same $m$. Other rows abstain. This solves a restricted empirical LP. Neither the schedule nor the sample size is globally optimized.

Round weights down to multiples of $10^{-8}$. Independently [verify](verify.py) by exact rational arithmetic using the displayed formula, with common factors $25^N$ and $10^8$ and hypergeometric denominators. Coefficients above the last row vanish. All 12 main and shared tables have maximum coefficient below .049990002. The largest difference between that upper bound per table and a numerical grid lower estimate of its relaxed supremum is under .000036 in probability. Only the upper bound is required and verified exactly. [Checks](verified.log)

### Unresolved verdicts

A fine-stage unknown cannot earn a clearance. A coarse-stage unknown is harder because changing $s$ changes both the action and the identities of those audited.

* **Arbitrary censoring with unchanged ideal tapes.** Include all unresolved screens among $s$ observed survivors. With $h$ unresolved, the ideal count lies in $[s-h,s]$. Use the same ticket for every possible row. Abstain if any would abstain. Select an allowed prefix of the observed list no longer than the smallest proposed $m$ and require the largest proposed $c$ known clearances. Deleting spurious unknowns can only move known survivors earlier, so all credited clears belong to the ideal selected prefix and would suffice. This argument compares to the complete potential test, regardless of scheduling. It needs no missingness model.
* **Iid observed tapes.** If complete potential streams including unknowns are iid across draws and invariant to scheduling, declare each unresolved job retained forever from that point. Under a coupling to unchanged ideal outcomes the observed flags remain nested and observed $v\ge2G$. Apply the ordinary table. Within-job missingness can be informative. Cross-job outages or timing effects can break the iid argument.

Never select between these treatments after inspecting results. The second treatment cannot be inferred from the aggregate failure rate. Replay counting only needs proof of enough genuine clearances and tolerates arbitrary censoring under the first coupling.

## B. Independent multilevel corrections

For the separate multilevel estimator use increasing caps $(2^\ell K_0,4^\ell L_0)$. Each finer walk gives the associated coarser answer on the same draw. Let $F_\ell$ indicate retention, $p_0=EF_0$, $C_\ell=F_{\ell-1}-F_\ell\ge0$, and $z=\sum_{\ell=1}^J EC_\ell$. Then $p_0-z=EF_J\ge2G$. Take $n_0$ iid base flags and independent samples of size $n_\ell$ per correction level. Freeze all counts and a tilt $\lambda>0$ prior to testing. Let $M=\sum_{\ell\ge1}n_\ell$, $k$ the base count and

$$E_c=\prod_{\ell=1}^J\prod_{i=1}^{n_\ell}(1+\lambda C_{\ell i}/n_\ell).$$

**Theorem 2.** Certify if the entire computation fits with known outcomes and

$$\sup_{0\le a\le1-\tau} F_{\mathrm{Bin}(n_0,\tau+a)}(k)
(1+\lambda a/M)^M \le .05 E_c,$$

where $F$ denotes a lower cumulative probability. This test has size at most .05.

**Proof.** Under the null $p_0\ge\tau+z$. Conditional on all credits, the binomial lower-tail probability at $\tau+z$ is super-uniform by independence and stochastic ordering. Evaluating the supremum at $a=z$ bounds the conditional pass probability by $.05 E_c/(1+\lambda z/M)^M$. Independence and arithmetic-geometric mean give $E[E_c]=\prod_\ell(1+\lambda EC_\ell/n_\ell)^{n_\ell}\le(1+\lambda z/M)^M$. Integrate and then restrict to studies within budget. The product bound is attained for equal per-observation expected contributions if those means are feasible. The test as a whole can be conservative.

For $r=\tau+a$, the log CDF derivative is $-(n_0-k)b(k;n_0,r)/[(1-r)F(k)]$ for $r<1$. Its magnitude increases because every mass below $k$ divided by mass at $k$ decreases. The added growth term has decreasing log derivative. Bracket the maximum by bisection and multiply the CDF at the left by growth at the right. [Exact check](exact.py) uses integer derivative signs, rational endpoint products and 45-digit decimal logs. For every used $k$ the numerical log price plus $10^{-6}$ covers this bound. Larger $k$ abstain. [Price checks](price_check.csv)

The allocation heuristic $n_\ell\propto\sqrt{\operatorname{Var}(Y_\ell)/E[\text{cost}_\ell]}$ minimizes variance at fixed expected price by Cauchy–Schwarz with $Y_0=F_0,Y_\ell=C_\ell$. It does not optimize capped power. The [previous worst-case separation](../audit/COMPLEXITY.md) uses different counts and a Chebyshev test. Its near-quadratic upper bound does not automatically apply to the fitted tests here.

**Antithetic control.** After an original failure, use the positive part of an average of paired increments. Its conditional mean upper-bounds the positive part of the true mean by Jensen. Randomize the coarse value to a binary base of that mean. For independent equal halves with means $a,b$, the credit $[a_++b_+]/2-[(a+b)/2]_+$ is nonnegative. On original success all outcomes are zero. The same telescoping proof holds with $\tau=.02$. This tests one implementation. Randomizing the base discards information.

## C. A sharp power benchmark for selective tests

Suppose a test has size at most $\alpha$ for every completed iid nested-pair law with $v\ge\tau$, and its capped pass event is contained in that completed pass event. This includes every verified table here. For an alternative $v<\tau$, set $j$ to the smallest integer with $F_{N,\tau}(j)\ge\alpha$ and $f=[\alpha-F_{N,\tau}(j-1)]/b(j;N,\tau)$. Then capped power is at most

$$F_{N,v}(j-1)+f b(j;N,v)\ \le\ F_{N,2G}(j-1)+f b(j;N,2G).$$

Here $F_{N,r}$ is a binomial CDF. To prove it, supply all $N$ complete pairs to the observer. Choose the null with $v'=\tau$ and the alternative's same conditional distribution of $U$ given $V$ (in particular $\Pr(U=1\mid V=0)=(u-v)/(1-v)$). This is a permissible nested-pair null. The likelihood ratio now depends only on the number of fine flags and decreases in that number. Neyman–Pearson gives the randomized lower-tail rule above, which itself has size at most $\alpha$ across the entire nested class. This proves sharpness when full observations are free. If $v\ge\tau$ power is already bounded by $\alpha$. If $2G<\tau$, using $2G$ in the displayed ceiling remains safe in that case too.

Thus selective follow-up can save work, change the affordable $N$, or improve the chance of finishing with a given budget. It cannot beat fully observed randomized counting at fixed $N$ in the relaxed experiment. The auxiliary null need not correspond to a physical prefix distribution. Tests exploiting additional replay structure or using the cost itself for inference are outside the claim. [Numerical benchmarks](ceiling.csv)
