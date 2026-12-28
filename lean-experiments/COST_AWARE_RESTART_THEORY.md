# When can sparse suffix probes certify independent restart?

Research note for the Lean restart project · 25 December 2026

**Main result.** For a fixed theorem, one new suffix per independently sampled failed original identifies a second moment. That moment gives sharp bounds for every blind retry count at once. A different calculation bounds even a selector that reads the completed failure and knows the true quality of every prefix. We give an exact one-dimensional optimization for a binary choice, and a sharp martingale formulation for multiple cuts and mixed allocations. The bounds concern population probabilities. No experiments or reanalysis of stored outcomes were performed.

## 1. Model and observable quantities

Fix a theorem, prompt, sampler, full horizon and binary endpoint verifier. Let $F$ be failure of the original full draw, $q=P(F)$, with $0<q<1$. Let $X_j=P(F\mid\mathcal F_j)$ at a predetermined cut $j$, where the information sets are nested prefixes and $X_0=q$. A fresh suffix from that exact state has failure probability $X_j$. If termination occurred before a cut, use an absorbing endpoint. Terminal failures then have $X_j=1$. Filtering to eligible live prefixes changes the law.

The initial generation is sunk. The remaining budget is $B$. A full restart costs $c_0>0$ and a suffix at $j$ costs $c_j>0$. These are deterministic charges, possibly caps including a fixed verifier and cache charge. The endpoint always uses the original horizon. Let $k=\lfloor B/c_0\rfloor\ge1$ and $m_j=\lfloor B/c_j\rfloor$. Skip unaffordable cuts. Restart coverage after failure is $R=1-q^k$. All retry draws have independent random seeds given the states reused. There is no change of prompt, feedback injection, hard exclusion or reward tilt. Stopping at success is harmless.

For each assigned failed original, draw **one new suffix** at the assigned cut. Across repetitions let

$$
a_j=P(\text{new suffix fails}\mid F)=E[X_j\mid F]
=\frac{E[X_j^2]}q=q+\frac{\operatorname{Var}(X_j)}q.
$$

Indeed $E[1_F g(X_j)]=E[X_jg(X_j)]$. Therefore $q\le a_1\le\dots\le a_d\le1$ by conditional Jensen. The observable $a_j$ concerns a **failure**. Its complement is recovery. These probabilities are specific to a theorem. Independent randomized assignment of one cut to each failed original suffices for the marginal measurements below. No original failed suffix counts as its own probe.

For multiple cuts, write $x=(x_1,\ldots,x_d)$. A schedule $n=(n_0,\ldots,n_d)$ can spend its budget on fresh restarts and independent suffixes from the **original** path. Its conditional miss probability is

$$
D_n(x)=q^{n_0}\prod_{j=1}^d x_j^{n_j},\qquad
\mathcal A_B=\{n\in\mathbb N_0^{d+1}:\sum_j c_j n_j\le B\}.
$$

Use $0^0=1$. A finite menu with other deterministic charges works too. Separate schedules fixed in advance from selectors choosing a schedule after inspecting the failed proof. The original path and all prefix qualities can be available to the latter. The policy may revise its next action after each failure if it stays within this menu of states. New retry prefixes are excluded here. Section 6 treats predetermined trees that can branch off retries.

## 2. Sharp bounds for a fixed cut

Drop $j$ and set $a=a_j$, $b=q(1-a)/(1-q)$, so $0\le b\le q\le a\le1$. For $m\ge1$ the probability that all $m$ suffix retries fail, conditional on the original failure, satisfies

$$
\boxed{L_m=a^m\ \le\ D_m=\frac{E[X^{m+1}]}q\ \le\ U_m=1-(1-a)\frac{1-b^m}{1-b}.}
$$

**Proof.** The lower bound is Jensen under the law conditional on $F$. It is attained by $X\in\{0,a\}$ with $P(X=a)=q/a$. For the upper bound, condition instead on original success, under which $E[X\mid F^c]=b$. Then

$$
1-D_m=\frac{E[X(1-X^m)]}{q}
=\frac{1-q}q\sum_{i=1}^{m} E[X^i\mid F^c]
\ge\frac{1-q}q\sum_{i=1}^{m} b^i.
$$

Equality holds for $X\in\{b,1\}$ with $P(X=b)=(1-q)/(1-b)$. Both extremizers have mean $q$ and second moment $qa$. Complete the construction by drawing the original failure as a Bernoulli variable with parameter $X$. Mixtures fill the interval. The same two laws attain their respective endpoints for **every** $m$. This is a two-moment bound with an elementary proof using both outcome-conditioned laws.

**Decision rule.** For the pure suffix plan at a cut, its advantage over restart belongs to $[q^k-U_m,\ q^k-L_m]$. Thus

- $L_m\ge q^k$ certifies restart weakly dominates.
- $U_m<q^k$ certifies suffix reuse strictly wins.
- $L_m<q^k<U_m$ admits either ranking. At equality an endpoint permits a tie.
- $q^k-L_m\le\delta$ suffices for one-sided near-optimality against this plan. If the upper endpoint exceeds $\delta$ a compatible law beats the margin.

**Joint sharpness across cuts.** These separate endpoints really can occur simultaneously for all cuts. For the lower endpoint, start at $a_0=q$. A process at $a_{j-1}$ goes to $a_j$ with probability $a_{j-1}/a_j$ and otherwise to absorbing zero. For the upper endpoint start at $b_0=q$ and, from $b_{j-1}$, go to $b_j$ with probability $(1-b_{j-1})/(1-b_j)$ and otherwise to absorbing one. These are martingales with the required marginals. Append a final Bernoulli failure draw. Consequently for a menu of pure plans (including restart) the endpoints of the best fixed plan's gain are exactly the maxima of the respective lower and upper gains, including zero. This extends to a menu allowing $r$ fresh restarts and $m$ suffixes at **one** depth by multiplying both miss endpoints by $q^r$.

**A stronger fixed-budget test.** At one cut with arbitrary mixes of restarts and suffixes, the exact largest possible gain compatible with $q,a$ is

$$
q^k-\min_{0\le m\le\lfloor B/c_j\rfloor}
q^{\lfloor(B-mc_j)/c_0\rfloor}a^m.
$$

This checks leftover capacity. Comparing only two pure plans can miss a winning mixture. If $B=kc_0$, the per-cost condition $-\log(a)/c_j\le-\log(q)/c_0$ guarantees restart for every such mixture. With slack use the integer expression. If an extra suffix fits alongside $k$ restarts, the gain from that single suffix is exactly $q^k(1-a)$.

Do not multiply the $a_j$ bounds across different cuts of the **same** original. For instance let $X_1$ be 0.4 or 0.6 with equal probability. From 0.4 let $X_2$ jump to a Bernoulli outcome of mean 0.4, and from 0.6 let it stay fixed. Then $q=0.5$, $a_1=0.52$, $a_2=0.76$, and $E[X_1X_2\mid F]=0.376<0.3952=a_1a_2$. Section 5 avoids that independence error.

## 3. Exact opportunity for a failure-informed selector at one cut

Let $t=q^k$. After inspecting the failure the selector can choose either $k$ restarts or $m$ suffixes at the given cut. Conditional on $X=x$, the maximum gain is $(t-x^m)_+$. With $h(x)=x(t-x^m)_+$, the expected oracle gain is $E[h(X)]/q$. The extra factor $x$ is essential because we observe a failed original. A selector need not know the true $x$ for this upper bound to apply.

### Theorem 1. Sharp worst-case oracle gain

For $q<a<1$ put $v=q(a-q)$ and $b=q(1-a)/(1-q)$. Define

$$
W(z)=\begin{cases}
\dfrac{zv}{q[v+(q-z)^2]}, & 0\le z\le b,\\[5pt]
\dfrac{1-a}{1-z}, & b\le z\le a.
\end{cases}
$$

Then the **smallest universal upper bound** given only $q,a$ on the conditional gain of any such selector is

$$
\boxed{G^*=\max_{0\le z\le a} W(z)(q^k-z^m)_+.}
$$

For $a=q$, $X=q$ almost surely and the answer is $(t-q^m)_+$. For $a=1$, $X\in\{0,1\}$ and the answer is zero. The binary choice excludes mixed schedules unless one of these two choices always minimizes failure, as when $B=kc_0=mc_j$. In that divisible case log failure is linear in allocated counts, so one of the two pure plans suffices at known $x$, including endpoint cases by continuity.

**Proof.** Under the failed-original law $\nu$, the variable $X$ satisfies
$$
0<X\le1,\qquad E_\nu X=a,\qquad E_\nu[1/X]=P(X>0)/q\le1/q.
$$
Conversely these conditions suffice. Recover the unconditional law by putting $q\,d\nu(x)/x$ on $(0,1]$ and the remaining mass at zero, then append a Bernoulli failure of probability $x$. This inverse-moment constraint is the extra information available because the original failure rate was recorded.

Let $A=\{X^m<t\}$ be the region where the oracle prefers suffixes. Write $w=\nu(A)$, $z=E_\nu[X\mid A]$ when $w>0$. Since this is a lower tail, $z\le a$. Conditional Jensen bounds the gain by $w(t-z^m)$. The remaining mass has mean at most one, so $w\le(1-a)/(1-z)$. Applying Jensen to $1/X$ separately on the two groups gives

$$
\frac wz+\frac{(1-w)^2}{a-wz}\le\frac1q
\quad\Rightarrow\quad
w\le\frac{zv}{q[v+(q-z)^2]}.
$$

For $w=1$ set $z=a$ and omit the empty group. The smaller bound is the first branch of $W$ below $b$ and the second above $b$, by subtraction. This proves the upper bound.

For any $0<z\le a$, take $w=W(z)$ and put failed-original masses $w$ at $z$ and $1-w$ at $(a-wz)/(1-w)$, omitting an empty group. Both constraints hold and the second atom is at least $z$. Applying the inverse construction yields an admissible unconditional law. A selector that uses suffixes at $z$ if profitable and restarts elsewhere attains the displayed term. Maximizing proves sharpness. Equivalently the extremizers before conditioning use two atoms or $\{0,z,1\}$.

**Evaluation without a grid.** On the first branch restricted to positive gain the derivative has the sign of $h'(z)[v+(q-z)^2]+2(q-z)h(z)$. Its derivative is $h''(z)[v+(q-z)^2]-2h(z)<0$. On the second branch the sign is that of $t-z^{m-1}(m-(m-1)z)$, nonincreasing. Thus one checks the endpoints and at most one root per branch.

### Corollary. Exact convex program for arbitrarily mixed schedules at one cut

Index all affordable plans by $i$ with $r_i$ fresh restarts and $m_i$ suffix retries. Include pure restart. For a failure-informed choice of plan let $w_i$ be its probability under $\nu$ and $z_i$ the mean of $X$ in its group. The exact worst-case advantage over pure restart is

$$
\max\sum_i w_i(t-q^{r_i}z_i^{m_i})
\quad\text{subject to}\quad
\sum_i w_i=1,\quad \sum_i w_i z_i=a,\quad \sum_i w_i/z_i\le1/q,
\quad w_i\ge0,\quad 0<z_i\le1.
$$

Jensen in each group gives the upper bound for both the objective and the required inverse-moment budget. Conversely replace each nonempty group by a single atom $z_i$ of mass $w_i$ and use the inverse construction. If several groups share the same value the selector can randomize or choose the best plan there. Substituting $s_i=w_i z_i$ makes this a convex optimization problem. The objective subtracts convex perspectives $q^{r_i}w_i(s_i/w_i)^{m_i}$ and the last sum is $\sum_i w_i^2/s_i$, with zero contributions at $w_i=s_i=0$. Use $0\le s_i\le w_i$. Exponents zero contribute the linear term $q^{r_i}w_i$. At a fixed suffix count only the largest affordable restart count matters.

### Simple analytic certificates for the binary choice
 Independently of the optimization, the function $x(1-x)$ has known expectation $q(1-a)$. Therefore

$$
G_{\rm oracle}\le(1-a)\max_{0\le z<1}\frac{(t-z^m)_+}{1-z}.
$$

This certificate is sharp whenever a maximizing $z$ belongs to $[b,a]$. For $m>1$ the maximizer solves $z^{m-1}(m-(m-1)z)=t$, with a unique root in $(0,1)$. A second bound follows from the Lipschitz constant $m$ of $x^m$ and Cauchy–Schwarz. Specifically $(t-X^m)_+\le(t-q^m)_++m(q-X)_+$ and $E[X(q-X)_+]\le q E[(q-X)_+]\le q\sqrt v/2$. Thus the gain is at most $(t-q^m)_++m\sqrt v/2$. Take the smallest valid bound, including $t$. These bounds capture different regimes.

**Why exact adaptive dominance is rare.** Whenever $q<a<1$, a feasible two-point law has a positive atom $0<z<\min(b,c)$, hence a strictly positive oracle gain. No exact universal dominance statement against this selector follows from the two moments in the interior. A small certified tolerance is the meaningful objective.

## 4. A worked counterexample and a positive certificate

These are constructed probability laws, not Lean data. Suppose $q=1/2$, $a=3/4$, and the same budget buys one restart or two suffixes. Then $b=1/4$. Fixed two-suffix coverage is between $5/16$ and $7/16$, always below restart's $1/2$.

- In the law on $\{0,3/4\}$ every failed original has $X=3/4$. Even a perfect selector restarts.
- In the law on $\{1/4,1\}$, one third of failed originals have $X=1/4$. The oracle uses suffixes there and restarts elsewhere. Its gain is $7/48$, about 14.58 percentage points.
- The exact worst case is slightly larger. The analytic maximum occurs at $z=1-1/\sqrt{2}\in[b,a]$, giving a sharp gain of $(2-\sqrt{2})/4$, about 14.64 points.

With the same costs and $q$ but $a=0.98$, the same maximizing $z$ lies in $[0.02,0.98]$. Even the perfect selector can gain at most $0.02(2-\sqrt{2})$, about **1.17 points**. This is a population statement. A confidence bound has to include uncertainty in both rates.

## 5. Several cuts, mixed allocations, and a sharp bound for all selectors

### Theorem 2. Sharp characterization from marginal probe rates

Let $\mathcal M$ be the set of laws of $[0,1]$-valued martingales $X_0=q,X_1,\ldots,X_d$ with $E[X_j^2]=qa_j$. For a fixed menu $\mathcal A_B$ containing pure restart, define

$$
H(x)=x_d\left[q^k-\min_{n\in\mathcal A_B} D_n(x)\right].
$$

The least universal upper bound on the conditional advantage of **any** selector of schedules from the original path is

$$
\boxed{G_B^*=\frac1q\max_{\mu\in\mathcal M} E_\mu H(X).}
$$

The maximization ranges over possible provers with the measured moments, not over future retry outcomes. It admits this equivalent dual with only $d$ real moment prices and a sequence of concave envelopes. Set

$$
V_d^\lambda(x)=H(x)-\sum_{j=1}^d\lambda_jx_j^2.
$$

For $j=d,\ldots,1$, take the least concave majorant on $[0,1]$ of $z\mapsto V_j^\lambda(x_1,\ldots,x_{j-1},z)$ and evaluate it at $x_{j-1}$ to obtain $V_{j-1}^\lambda$. Then

$$
qG_B^*=\inf_{\lambda\in\mathbb R^d}
\left\{\sum_{j=1}^d\lambda_jqa_j+V_0^\lambda\right\}.
$$

Any choice of prices and certified upper envelopes supplies a valid certificate. Sampling a few grid points without a bound between them does not. The dual is a mathematical characterization, not a claim of computational efficiency.

**Proof.** Conditional on the entire failed original, independent retries at each saved prefix have miss probabilities $x_j$. Once the prefix probabilities are known, even an adaptive policy cannot improve on the best allocation. Along a failure-only history the next action leaves a subproblem with the same option probabilities and a smaller budget. Induction gives the minimum product in the display. Observing a failed retry's text cannot improve the oracle if no new states or changes to sampling become available. Taking conditional expectations with respect to the original failure inserts the density $X_d/q$.

Conversely, any law in $\mathcal M$ can be implemented by revealing its coordinates as successive signals and appending a Bernoulli failure with conditional probability $X_d$. By the tower property its prefix probabilities are exactly the coordinates. A selector observing these signals attains the pointwise minimum. This proves sharpness over unrestricted prefix signal spaces with these marginal moments. Additional restrictions on an actual prover, allowed token alphabets, observable diagnostics or cross-cut joint measurements may tighten it.

The set of path laws with fixed start satisfying the martingale equations against continuous functions of past coordinates is convex and weakly compact. The moment constraints are continuous, and so is $H$ for a finite menu. Projecting the set onto the moment and objective coordinates gives a compact convex set. Its upper boundary is the infimum of affine majorants, giving the dual with an infimum even for boundary moments. With the moment constraints priced out, maximizing the conditional expectation at each step over distributions of a given mean is exactly taking the concave envelope at that mean. Two points suffice for each such one-step optimization. This proves the recursion. It does not imply that a single binary tree satisfies all the original moment constraints.

**Scope.** The analogous exact worst-case bound for schedules chosen before observing the failure is obtained by taking the maximum over $n$ **outside** the expectation and replacing $H$ by $x_d(q^k-D_n(x))$. More independent suffix probes at a depth give constraints $E[X_j^{r+1}]=qP(r\text{ probe misses}\mid F)$, using distinct suffixes. Joint probes on the same failed original similarly give mixed moments after weighting by $X_d$. They can be added to the dual.

### A usable bound without solving the dual

For $0\le z\le1$ let $g(z)=q^k-\min_{n\in\mathcal A_B}q^{n_0}z^{\sum_{j>0}n_j}$. It is nonincreasing, nonnegative, piecewise smooth and $g(1)=0$. Setting every suffix miss probability to the smallest along the original path can only favor the selector. Write $Z=\min_{1\le j\le d}X_j$ excluding restart. For $0<u<1$ let

$$
C(u)=\min\left(1,\frac{1-a_1}{1-u},\frac{u(1-q)}{q(1-u)}\right).
$$

When $u<q$ one may also include the term
$$
\frac{u}{q}\frac{v_d}{v_d+(q-u)^2},\qquad v_d=q(a_d-q).
$$

Then every selector satisfies

$$
G_B^*\le E[g(Z)\mid F]\quad\text{with the expectation maximized over compatible laws}
\quad\le\int_0^1(-g'(u))C(u)\,du.
$$

To see this, condition on $F$. The sequence $1-X_j$ is then a nonnegative supermartingale since $E[X_{j+1}\mid\mathcal F_j,F]=E[X_{j+1}^2\mid\mathcal F_j]/X_j\ge X_j$ almost surely on $F$. The maximal inequality starting at the first cut yields the second entry in $C$. For the others, under the original law stop at the first $X_j\le u$ or the last cut. On the crossing event, the conditional chance of failure at that stopping time is at most $u$. The stopped state has mean $q$, lies in $[0,1]$ and has variance at most $v_d$. Apply Markov to its complement or the one-sided variance inequality to its lower tail, then multiply by $u/q$. Integrating the resulting bound on $P(Z\le u\mid F)$ proves the claim. This argument incurs no multiplicative penalty for the number of cuts. Replacing each cost by the cheapest available implicitly gives the best quality at that price, which can be loose. The exact dual preserves the quality and price pairing.

## 6. Separate extension to predetermined branching trees

A different policy class allows suffixes of retries to be reused, with topology and depths fixed independently of content. Include one designated initial path, condition it on failure, and charge the rest of the tree. Let $w_j$ sum outdegree minus one over branching vertices at depth $j$, including the root when applicable. Each additional leaf can be charged as a new suffix from its fork, so a deterministic additive cost is $\sum_j w_jc_j$. Set $a_0=q$. Write

$$
b_j=q(1-a_j)/(1-q),\qquad
\ell_j=\frac{(1-q)b_j\log b_j}{q(1-b_j)},\qquad 0\log0=0.
$$

Then the conditional probability of missing everywhere is at least

$$
\boxed{\exp\left(\sum_j w_j\ell_j\right).}
$$

**Proof.** Construct an auxiliary law by generating each edge segment conditional on eventual failure given its parent prefix. Each leaf has the original path law conditioned on failure. Along one edge the density ratio of auxiliary to ordinary transition is the child failure probability divided by the parent failure probability. Multiplying these ratios telescopes. On the all-failure event the inverse ratio is $q$ times the product of $X_v^{\deg(v)-1}$ over branching nodes, where $X_v$ includes the root value $q$. Zero-probability failure states never occur under the auxiliary law. Thus conditioning on the designated original failure cancels $q$. Jensen bounds the remaining expectation of the product below by the exponential of the sum of the expected logs, with multiplicities. Each expected log is $E[X_j\log X_j]/q$.

Finally $x\log x/(1-x)$, continuously extended at both ends, is convex on $[0,1]$. Its expansion in $w=1-x$ is $-1+\sum_{n\ge1}w^n/[n(n+1)]$. Jensen under original success gives $E[X_j\log X_j]/q\ge\ell_j$. This proves the bound. It refines the depth-free equal-leaf comparison because $\ell_j\ge\log q$ by convexity of $x\log x$. It can still be weaker than the sharp one-cut bound since $\ell_j\le\log a_j$.

**Budget consequence.** Let $K(B)$ be the largest $\sum_j w_j(-\ell_j)$ for nonnegative integer counts with $\sum_j w_j c_j\le B$. All such predetermined retry trees have gain at most $q^k-\exp(-K(B))$. This is an integer knapsack bound. At $B=kc_0$, it suffices that $-\ell_j/c_j\le-\log q/c_0$ for every allowed fork. For a simple tree this is sufficient, not necessary. The result does not cover choosing a new tree adaptively based on retry content. Theorem 2 and this tree bound address different policy classes.

## 7. Statistical guarantees and deployment assumptions

A practical design can assign a depth independently to each original draw, then generate a new suffix only after failure. In the stratum assigned depth $j$ the three observable categories have probabilities

$$
(1-q,\ q(1-a_j),\ qa_j)
$$

for original pass, fail then pass, and fail then fail. One can construct a joint confidence set using simultaneous exact binomial intervals on $q$ and each $qa_j$ from the unconditional indicators, with Bonferroni allocation across the probabilities and theorems being certified. Dependence among these intervals is harmless. Impose $q^2\le qa_1\le\ldots\le qa_d\le q$. A missing stratum contributes no information. An empty joint set is a diagnostic, not proof. Use the supremum of the desired gain bound over this set. If the result is at most $\delta$, declare near-optimality at the chosen confidence level. For fixed observed costs, the same simultaneous region supports every budget and schedule expressed solely through these same parameters. If cost or other parameters are estimated, include their uncertainty too.

A theorem with no failure has no conditional retry question. For unconditional improvement multiply conditional gain by $q$ before averaging using prespecified theorem weights. For a workload conditioned on failure, normalize the weighted sum by the weighted average failure probability. Pooling $q$ and $a$ across hard and easy theorems inside nonlinear expressions is generally invalid. One suffix per failed original **does not** mean one original per theorem. Large uncertainty can make even sharp identification bounds unusable. Sparse probes are diagnostics, not free deployment actions.

This model fixes completed draws, horizon, endpoint checks, charged budgets, and exact prefix conditioning. It does not justify using live-only cohorts, compiler feedback to alter generation, changed temperatures, different horizons, randomized wall-clock costs, or recycling unused EOS tokens. If a positive selection cost is ignored, a free oracle is conservative for an upper bound. If accounting understates the number of real retry opportunities, the certificate can fail.

## 8. Optional flow extension

Suppose an unguided reference procedure with the same original failure law has conditional coverage at most $u<R$, and a guided procedure has law $Q$ absolutely continuous relative to the reference law $P$. By binary data processing, $\operatorname{kl}(S_Q\Vert S_P)\le D_{\rm KL}(Q\Vert P)$. Hence $D_{\rm KL}(Q\Vert P)<\operatorname{kl}(R\Vert u)$ rules out beating restart. The reference can be a fixed disadvantaged suffix plan. If the policy class already contains restart, one cannot assume its upper bound is below $R$. For near-optimality use target $R+\delta<1$ if it exceeds $u$. Charge steering, and bound the joint divergence of the whole procedure including adaptive choices. Marginal token shifts do not suffice. This is a standard information-theoretic corollary, not the main result.

## 9. Novelty assessment and priorities

This assessment reflects targeted primary-source searches, including preprints. The results here are proposed mathematical derivations. They have not been formally verified or refereed.

- **Equal-leaf dominance is prior work.** [Pemantle and Peres, Theorem 1 and Eq. (1)](https://arxiv.org/pdf/math/0404044#page=3) already compare independent paths with predetermined trees. The [collaborator's proposition](https://github.com/MLi0118/fragility/blob/59c7700df14567626610d66c6b0aa90234650a0f/proof-fragility-short/trajectory_flow/RESTART.md) specializes this to an initial failure and one cut. [When More Sampling Hurts, Prop. 3](https://arxiv.org/pdf/2606.28661#page=8) gives the related mixture inequality in LLM inference.
- **Fixed-cut moment bounds have limited mathematical novelty.** [What Fixed-Rollout pass@k Evaluations Can Identify](https://arxiv.org/pdf/2609.09245) gives sharp intervals using a classical bounded moment problem. Our original-probe pair identifies the probabilities of both failures and of marginal failure. Under the model this determines the two-draw count law even though probes follow only failures. Section 2 is a direct special case for miss probabilities after dividing by q. [Two Calls, Two Moments](https://arxiv.org/pdf/2605.03379) uses related two-moment reasoning for vote accuracy. The joint nested construction and cost interpretation are useful additions.
- **The adaptive policy target is the most promising contribution.** [Test-Time Scaling via Error Localization, Thm. 1](https://arxiv.org/pdf/2607.21453#page=6) evaluates a chosen anchor. [It's the Problem, Not the Path](https://arxiv.org/abs/2609.03436) compares empirical continuation to restart curves. [Repair, Retry, and the Cost of Hindsight](https://arxiv.org/abs/2610.22698) studies prompt-based repair. I did not find an exact match in those papers for the sharp ex ante bound on a cost-constrained selector from failure-only probes. This is an application-specific novelty claim to investigate, not a first-priority assertion.
- **Credit the mathematical machinery.** [Bertsimas and Popescu](https://doi.org/10.1137/S1052623401399903) study optimal moment inequalities. [Distributionally Robust Optimization](https://arxiv.org/abs/2411.02549) develops worst-case expectations and tractable reformulations. The grouping argument and perspectives in Section 3 use standard ideas. [Martingale Inequalities and Deterministic Counterparts](https://arxiv.org/abs/1401.4698), [The Maximum Maximum of a Martingale](https://arxiv.org/abs/1203.6877) and [upper bounds from finitely many option prices](https://arxiv.org/abs/1907.09144) anticipate the concave-envelope, pathwise and moment-constrained methods of Section 5. The payoff, observation model and retry decisions are the specialization.
- **The tree bound deserves a separate priority check.** The auxiliary branching measure and log inequality resemble entropy proofs for trees in [Some Advances on Sidorenko's Conjecture](https://arxiv.org/pdf/1510.06533#page=4). The use of failure-selected moments as per-depth prices appears promising. Do not claim the underlying change of measure or Jensen argument as new.

**Paper decision.** Lead with the question of how much a perfect diagnostic could buy under fixed cost. Give the sharp binary bound, mixed-plan program, several-cut characterization and the impossibility of a stronger guarantee from those moments alone. Keep the predetermined tree extension if it improves practical coverage of the policy class. Evidence for practical value must show that finite-sample bounds certify a meaningful fraction of previously unseen problems at realistic cost. Count abstentions, include cases where reuse wins, and compare probe expenditure to the cost of evaluating the target policies directly. The existing two-stream live-proof replays do not establish this.
