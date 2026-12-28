# A one-sided measurement of the oracle gain

## Target and assumptions

Fix a theorem, a prefix, one 256-token attempt price, and a cut at 128. Let q be the fresh failure probability and x the conditional failure probability of a continuation. Draw iid theorems with replacement. Given a theorem, fresh attempts are independent. Given the saved prefix and theorem, repeated endings are independent, identically distributed, and independent of the new fresh attempts. All use the same decoder, horizon and deterministic endpoint definition. Absorbed prefixes have x in {0,1}. The law is consistent, so E[X | theorem] = q. In the analysis below p, d and x are conditional quantities.

$$p=q(1-x^2),\qquad d=(1-q)x^2,\qquad p-d=q-x^2.$$

They are the probabilities of a suffix-only win and a restart-only win in a paired comparison. With the original failure required, the advantage of a selector that knows q and x over always restarting is

$$G=E[X(p-d)_+],\qquad \pi=E[Xp].$$

The gain includes all workload draws. The selector may choose between one independent fresh attempt and two endings at that single cut. Measurement can spend more on unusual prefixes. That does not enlarge the selector's budget. The theory below is a derivation for this project and has not undergone external review.

## 1. A gate that can be continued

A gate returns a flag and the reference prefix with conditional probability a x p. This **conditional** identity is essential. A gate matching only the average flag probability may bias which prefixes can be replayed. We use a = m/2 with m in {2,3,4}. Throughout, an ending is a binary trial with failure probability x. The first is the original, priced at 1. Each extra ending costs 1/2. Every fresh reference costs 1. Toss all coins independently.

For m=4, use the following rule. Start with two endings.

* Both fail. Require a success in the next two endings, stopping at the first success.
* Both pass. Require the third ending to fail.
* Split. Accept this stage with probability 1/2. Otherwise require at least one failure in the next two endings, stopping at the first failure.

If the requirement is unmet, return clean. Otherwise flag exactly when a new fresh attempt fails. Before the reference, the acceptance probability is

$$x^2(1-x^2)+(1-x)^2 x+2x(1-x)\{1/2+[1-(1-x)^2]/2\}=2x(1-x^2).$$

This gate uses at most five calls. It differs from the four-call amplification tree in [the earlier audit](../../branching/audit/AUDIT.md). For the class with up to four same-prefix endings and one reference used as a final filter, 2 is the largest such multiplier. Pad every decision with unused potential endings. Given i failures among four, let the mean acceptance probability be bᵢ. By uniqueness of the Bernstein representation of a x(1−x²), bᵢ must equal a[i/4 − i(i−1)(i−2)/24]. Thus b₂=b₃=a/2 ≤ 1. The displayed tree attains equality. More generally replace 4 and 24 by m and m(m−1)(m−2) for m≥3 in the respective fractions.

For m=3 use the earlier sibling-first tree. For m=2 stop clean on both agreements, and on a split require fresh failure followed by either a fair coin success or, if the coin fails, one more failed ending. This last variant can use three endings. The label m denotes twice the multiplier. All three conditional identities are checked in [walk.py](walk.py).

## 2. The replay theorem

Give each initial flag a lead of 1. On its prefix repeat independent paired comparisons. Add 1 on a suffix-only win, subtract 1 on a restart-only win and leave the lead unchanged otherwise. Clear permanently at zero. An unfinished flag counts against the certificate. A comparison costs 1.5 if the first ending succeeds, otherwise 2. Stop at a lead K, at a maximum L extra comparisons, or earlier at the investigator's discretion, always retaining an unfinished flag.

**Theorem.** Under a hypothetical unlimited continuation, the probability of a flag that never clears is exactly aG. In particular, every finite version has flag probability at least aG. Under iid sampling, for a planned N and a threshold j chosen in advance with

$$P\{\operatorname{Bin}(N,0.02a)\le j\}\le .05,$$

it is valid to certify G < .02 when N−j draws are demonstrably clean within the hard cap. For a fixed N the actual number of clearances needed after measuring all gates is the number of flags minus j, clipped below at zero.

**Proof.** For p>0 write r=d/p. The probability of reaching K before 0 from level 1 is 1/(1+r+⋯+r^{K−1}). This follows by solving the two-boundary difference equation after removing self-loops. Its limit is (1−r)₊, which equals the probability of never reaching zero since a walk confined strictly between the two finite boundaries exits almost surely. Multiply by a x p and average. At p=0 the gate never fires. For each draw assign an independent infinite sequence in advance. Actual clean draws are a subset of those with no permanent flag. A pass implies at most j permanent flags among all N potential draws. This proves size even with cross-draw adaptive scheduling, incomplete queues, caps, arbitrary stopping of individual walks and unresolved required verdicts counted as permanent flags. A missing measurement cannot change the ideal outcomes of any other draw. It is invalid to replace unresolved draws or a prefix to make a walk easier. The infinite experiment is a proof device and has no finite stopping rule on a permanent flag.

For a given N,j this also yields a ceiling on power for **any** such schedule at a planning law with gain G, namely BinCDF(j,N,aG). In the central Goedel plan N=544,j=14,a=2 it is 82.14%. This is a ceiling for that choice of gate and count rule. It does not apply to every test.

## 3. Optimal orders for approximating the gain

Use K alone first. Write H_K for the flag probability. Conditional on x,q, the normalized excess over the target equals

$$x\max(p,d)\frac{v^K}{1+v+\cdots+v^{K-1}},\qquad v=\frac{\min(p,d)}{\max(p,d)},$$

with zero for p=d=0. This follows from the same hitting probability on both sides of p=d. Since the denominator is at least K v^{K−1},

$$0\le H_K/a-G\le (\pi-G)/K\le 1/(4K).$$

The last inequality uses E[X³ | theorem] ≥ q³ and q²(1−q²) ≤ 1/4. The factor 1/K is attained on ties with p=d and positive mass, compatible with q=E[X | theorem] by putting mass x on X=x and the rest on X=0.

For an active flag let τ be the time to 0 or K. Summing the expected increments or solving the mean-time equation gives

$$p E[\tau\mid x,q,\text{flag}]=
\frac{\sum_{i=0}^{K-1}\sum_{l=0}^{i-1} r^l}{\sum_{i=0}^{K-1}r^i}\le K-1.$$

This expression includes r=1 by continuity. Multiplication by gate mass cancels p, even for arbitrarily rare disagreements. Expected extra charge is at most 2a(K−1)E[X]. A time cap only decreases cost.

For a time limit L alone let n=L+1. If Sₙ is the sum of n iid comparison increments, then

$$H_L/a=E[X E[(S_n)_+\mid X,Q]/n],\qquad
0\le H_L/a-G\le 1/(2\sqrt{2n}).$$

To see the identity, the gate supplies the probability of a first positive step times a x. Survival through n steps requires all partial sums strictly positive. For a cyclic word of integers ≤1 with sum s>0 exactly s of its n starting indices have this property, counting repetitions. Indeed start after the last visits to each level from the minimum of the partial sums through that minimum plus s−1. Unit upward steps ensure all those levels occur, and wrapping adds s. Conversely a valid start must follow a last visit at one of these levels, since the wrapped minimum must exceed the starting level if the minimum was earlier. Exchangeability then gives the formula. The error is bounded by half the standard deviation of Sₙ/n using the positive-part identity. A comparison is a difference of independent Bernoulli variables, so its variance is at most 1/2.

Using both caps, the excess is bounded by the sum of the two separate errors. A temporary survivor that eventually clears either reached K or remained positive through n steps. Thus uniform normalized excess ε is achievable with O(1/ε) worst-case **expected** charge and O(1/ε²) **maximum** charge simultaneously. For instance use K=ceil(1/(2ε)) and L+1=ceil(1/(2ε²)) for small ε. These conservative constants are unrelated to the fitted design search.

### Matching lower bounds for binary measurements

Consider any algorithm with a fixed positive multiplier a returning one binary flag with probability h such that G ≤ h/a ≤ G+ε on every workload. It may use arbitrary saved prefixes, fresh draws and internal randomness. It sees binary lineage observations and no external information. The following proof even allows revealing the latent type of each fresh prefix. It concerns the cost of a **single uniform approximation**. It does not lower-bound all tests of a fixed margin across a population.

Take one theorem. A fresh prefix has X=1/2 with probability θ and X=0 otherwise. Then q=θ/2 and G(θ)=θ(θ−1/2)₊/4. Only new prefix types convey information about θ. Conditional on those types all other randomization is parameter-free.

* **Expected cost.** Compare θ₀=1/2 with θ₂=1/2+t, t=16ε≤1/4. The output probabilities satisfy h₀≤aε and h₂≥2aε. Their binary relative entropy in that direction is at least (1−log 2)aε. This follows by monotonicity and the inequality u log(u/v) ≥ u−v for the complementary term. By the chain rule the information acquired is at most the mean number of fresh draws at θ₀ times −log(1−4t²)/2 ≤ 8t²/3 per draw. For random termination apply the chain rule to truncations and pass to the limit. Hence worst-case expected charge is Ω(1/ε) for fixed a.
* **Hard limit.** Suppose at most M≥1 fresh types can be inspected. Pad to M. Set t=1/(4√M) and use the same two endpoints. Let A be the sum of the square roots of the products of their one-type probabilities. The normalized geometric midpoint has θ₁=1/2+t/(1+√(1−4t²)). The midpoint product law on M draws is the pointwise geometric mean divided by Aᴹ. Cauchy–Schwarz for the conditional flag probability gives A^{2M} h₁² ≤ h₀h₂. Now A^{2M} ≥ (1−2t²)^M ≥ 7/8, G₁≥t/16 and G₂≤3t/16. Thus ε(ε+3t/16) ≥ 7t²/2048, implying ε ≥ t/64. Consequently maximum charge is Ω(1/ε²).

These arguments yield matching orders for both resources, including fully adaptive trees. The hard-limit argument also rules out an exact uniformly terminating finite-depth binary factory here. An almost-surely terminating exact factory is impossible as well, since an event of positive probability at θ₂ must have some finite accepting path of positive probability at θ₀.

## 4. Fixed-budget optimization

There is no distribution-independent maximizer specified by a budget alone. The user of the design must choose a planning law or a class over which to maximize minimum power. Here the objective is power under each central planning law separately. The tests control size under every law satisfying the assumptions, regardless of planning error.

### Exact characterization for deferred replay

Fix a gate, N, j, and a planning distribution. An optimal schedule in the class that issues ordered gates and replays pending flags is characterized by the following Bellman equation. Include in state s the remaining gate count, number already clean, pending leads, remaining depth allowances and all data needed for their posterior predictive laws. Completed gates create independent posterior distributions conditional on the observed gate transcript. Each pending job's posterior is updated only from its own observations. The planning mixture is fixed and known for this optimization. Let b denote remaining half-units. Legal actions include issuing the next gate or continuing any pending walk. For each action let (y,c) be its observable result and charge, with probabilities integrated over the current posterior. Then

$$V(s,b)=\max_{u}\sum_{y,c\le b} P(y,c\mid s,u)V(T(s,u,y),b-c).$$

Only c is restricted by b in this sum. An action that requires a call exceeding the cap terminates inconclusively. Return 1 for N−j clean, and 0 if the target has become impossible or no action remains. Backward induction is finite since each action costs at least one half-unit. Randomizing an action cannot improve this linear conditional objective. With individual calls as actions one may also include partial transcripts in s. This is an exact optimization **characterization**. Solving the whole state space at N near 600 was not attempted. The practical queue first collects all gates, then replays the smallest positive lead, breaking ties in draw order. It requires no fitted probabilities. It is evaluated by simulation.

### Numerical optimum for serial plans

In the simpler serial family finish each draw before starting the next, using fixed (m,K,L). Obtain a joint cost and flag law by propagating mass on the positive levels until absorption or timeout. Let D₀(z), D₁(z) be the two cost generating polynomials in half-units, including the gate. If r=N−j, the probability of certification within B full units is exactly

$$\sum_{c=0}^{2B}[z^c]D_0(z)^r\sum_{i=0}^j {r+i-1\choose i}D_1(z)^i.$$

The last observation is clean. This expression includes dependence of cost and label. For each allowance j only the smallest calibrated N need be considered. A larger one needs more clean draws and cannot help on any path. With at least three half-units per gate, 3r≤2B is necessary. Also j<N·.01m for these calibrated lower tails, so the enumerated allowances cover all feasible choices. The code verifies the chosen thresholds and their predecessors with integer arithmetic. It skips candidates bounded by the uncapped binomial power when they cannot improve an objective.

The menu consists of m=2,3,4, no replay or K in {2,3,4,5,7} and L in {4,8,12,16,24,32,48,64,96,128,192}, omitting K>L+1. These 165 combinations are exhaustively compared for each listed budget and the first crossing of 80% through B=4000. Polynomial evaluation uses FFT with transform length covering either the full degree or a Chernoff bound giving at most exp(−30) wraparound mass. For the latter, total charge to a successful stop is bounded by charge for N hypothetical complete draws. Floating point rounding still applies. Direct convolution checks a subset independently. No claim is made that this discrete menu contains the optimum among all possible tests.

### Why many cheap shallow blocks may fail

Let P be a fixed planning law of one complete block of m iid endings at one prefix and one fresh verdict. Include the original prefix terminal indicator. Exclude IDs, text, timing and the fresh reference's terminal tag. At each (x,q), the sufficient cell probabilities are Bin(m,x) for the ending failure count, split by the original terminal tag, times the independent fresh failure or success probability. The ending order is conditionally uniform given the count. Let R be **any** workload with G≥.02, viewed on those same cells.

If a size-.05 test attains 80% power under P, data processing for the event of certification requires

$$E_P[N] D(P\Vert R)\ge d(.8\Vert .05)>1.9064.$$

For a bounded adaptive number N of iid full blocks the left side follows by summing conditional information. For a partially observed block the full block can be generated hypothetically, so no rule that merely hides cells of each block can gain more information per started block. Conversion to (m+3)/2 units per block applies only when paying for complete blocks. A scheme starting with at least one fresh attempt always pays at least 1 per started block. The bound does not cover other lineages or extra replays, side information, or selection of theorem IDs.

We search for convenient alternatives R, then round their type counts to integer populations of size 1,888. The search need not achieve the best divergence. [check.py](check.py) reconstructs the resulting gains and cell probabilities with fractions from the saved decimal parameters, normalizes the planning weights and computes the KL values at 60-digit precision with upward slack. The reference P is an unrestricted fitted mixture. The null R uses exactly 1,888 sites. The numerical lower bounds are in [bounds.csv](bounds.csv).
