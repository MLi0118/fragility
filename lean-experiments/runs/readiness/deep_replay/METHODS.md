# What can be learned from the saved flags?

[Plan](PLAN.md) · [Analysis choices](ANALYSIS.md) · [Previous theory](../design2/THEORY.md)

## Scope

The workload is uniform sampling with replacement from 1,888 screened statements on Lean-Workbook fold 4. The model, theorem and exact saved prefix determine the conditional continuation failure probability $x$. Let $q$ be fresh failure probability on the same theorem, including all prefixes. The endpoint is a valid accepted proof at the original cap within 256 generated tokens. The retry comparison buys one fresh attempt or two independent 128-token endings of the prefix at 128. The workload gain of an oracle knowing these probabilities over restart after original failure is $G=E[X(q-X^2)_+]$. This is a single decision with fixed token allowances. The distribution of theorems, decoding assumptions and endpoint matter.

Assume independent workload draws, $E[X\mid\text{theorem}]=q$, fresh attempts independent conditional on theorem, and independent endings conditional on theorem and prefix, including independence of future streams from screening. Absorbed prefixes follow the fixed endpoint rule. Missing outcomes must not change other ideal streams. These requirements cannot be verified from a finite sample. We verified reproducibility, integrity and several necessary consequences.

**Historical selection.** The old sibling-first screen has flag probability $1.5xp$, with $p=q(1-x^2)$. This follows by summing the two split orientations and the two-initial-failures route, including the random coin. The proposed doubling screen has probability $2xp$. Thus the two screens induce the same ideal conditional distribution of flagged prefixes. Inference that uses this fact requires the same population and decoder and no selective missingness. The stopping rule, previously unresolved trials, and use of historical data to fit the planning models make this an exploratory check. A resolved flag can have an originally successful proof. The gate weights give the correct unconditional target without requiring every retained original to have failed.

**Measurement.** Each complete comparison draws one new fresh attempt and two new endings regardless of early clearance. Set $d=(1-q)x^2$. With lead one, add one when only the endings solve (probability $p$), subtract one when only fresh solves (probability $d$), and hold otherwise. Clearance is the first time the lead reaches zero. Later measurements do not undo it. The conditional probability of never clearing given a flag is $F=(1-d/p)_+$ for $p>0$. A zero-$p$ prefix has zero gate weight. For either gate multiplier $a$, $E[axp F]=aG$. A retained finite-depth flag bounds the corresponding permanent indicator from above. A cleared flag is one realization of a random walk, not a classification of which action is actually better at that prefix.

## Additional derivation using every outcome

This post-design analysis uses the whole common depth, including measurements beyond clearance. It was checked algebraically and numerically here. External review and a literature priority assessment remain open.

Let $t$ be the common depth, $K$ the number of fresh failures and $H$ the number of individual ending failures out of $2t$. Conditional on $x,q$, these are independent binomials with probabilities $q,x$. Rearrange fresh results uniformly, and separately rearrange all endings uniformly before forming $t$ pairs. Let $B$ count pairs in which both endings fail. Given $H=h$,

$$P(B=b\mid H=h)=\binom{t}{b}\binom{t-b}{h-2b}2^{h-2b}/\binom{2t}{h}$$

on its feasible support. Unconditionally given $x,q$, $B$ has binomial probability $x^2$ and is independent of $K$.

### Upper proxy by permutation averaging

Given $K=k,B=b$, match independent uniform binary words of length $t$ with those counts. Let $J$ be the number of overlapping failure positions. The steps have $k-J$ increases and $b-J$ decreases. Discard holds. Reflection gives the probability of not clearing as $(1+k-b)_+/(1+k-J)$. Average over the hypergeometric overlap $J$, then over $B$. This yields a conditional average $U$ of a finite-depth survival indicator. It retains its mean while dropping variation from the arrangement of the same data. It estimates finite-depth survival, which can exceed $F$.

Equivalently at fixed $k,b$ put

$$r(k,b)=\frac{(t-k)b}{(k+1)(t-b+1)},\qquad U(k,b)=(1-r(k,b))_+.$$

When $k<b$ every path clears. For $k\ge b$, exchange the initial parts of the two binary words up to the first point where pair failures exceed fresh failures by one. This bijects bad paths with all pairs of words with totals $k+1,b-1$. Taking counts gives the stated ratio. [The analysis](analyze.py) uses the overlap calculation. [A separate recount](recount.py) uses rational arithmetic and this reflection identity.

### A signed lower proxy from the same counts

Take $h(k,b)=1\{k>b\}$ and define

$$L(k,b)=h(k,b)-r(k,b)h(k+1,b-1).$$

The convention at $k=t$ or $b=0$ is that the second term vanishes. This statistic lies between −1 and 1, since a nonzero second term requires $b\le k+1$, where $r\le1$. Applying binomial probability ratios to shift $k$ up one and $b$ down one gives

$$p E[r(K,B)h(K+1,B-1)]=d E[h(K,B)].$$

There are no omitted boundary contributions because $h(0,b)=h(k,t)=0$. The identity extends to probability endpoints by continuity after multiplication by $p$. Hence $p E[L]=(p-d)P(K>B)\le(p-d)_+$. The conditional expectation over pairings given $K,H$ preserves this inequality. At fixed $k,b$ the difference $U-L$ equals one exactly when $b=k$ or $b=k+1$, and is zero otherwise. This pinpoints the ambiguity due to near-tied counts. [Grid checks](bracket.py) and [exhaustive small-depth checks](checks.py) test these identities.

On a new iid draw score zero for no gate flag and $L$ or $U$ for a flag. The population means divided by $a$ bracket $G$. The observed sample averages **are not confidence limits**. The records here have a random stopping time and small flag count. With a potentially spurious historical unknown use −1 and 1 for its worst signed and unsigned contributions. Treating it as zero gives a sensitivity scenario. A proxy above two points cannot establish that the true oracle gain exceeds two points.

### A stopping-aware evidence check

For a hypothetical prespecified diagnostic, let $\theta=1.5g_0$ at null gain $g_0$ and let $c=(1-\theta/2)/(1-\theta)$. A Bernoulli permanent flag gets factor $1/2$ and a clean draw gets factor $c$. For $G\ge g_0$ the conditional mean factor is at most one on a new independent draw. The resulting potential product is a nonnegative supermartingale, so the probability of ever exceeding 20 is at most .05. The finite audit may replace permanent flags by retained flags, including unresolved trials. This only reduces the product. Equivalently use factor $c(1-U)+U/2$ for a completed flag, since averaging the products over independent within-flag permutations gives that product of averages. For a prespecified design the latter also follows directly by coupling to the ideal iid finite-depth factors before censoring. Either argument permits the historical stopping time in the full potential-data filtration. Across multiple candidate statistics no best-looking result may be chosen without correction.

The fixed alternative is $g_0/2$ with $g_0=.02$. We also report where the averaged product would cross 20 as the null margin is increased. This is a scale diagnostic for this particular tilt. The historical data were already inspected and the procedure was developed afterward. The result is not a registered confidence bound or a replacement for the original decision.

## Planning and checks

* Clearance fractions use the number of saved resolved prefixes at each planned depth. The exact binomial intervals are illustrative under ideal iid conditional sampling. Their endpoints can be widened over censored outcomes. Selection, earlier verifier failures, clustering, reused data and multiple looks limit interpretation. Depths beyond 16 cover preselected subsets only.
* The prior laws predict a mixture over flagged prefixes proportional to $xp$. For each compare log probability of the joint $(K,H)$ counts to 100,000 ideal draws of a study with the same number of flags. The reported lower-tail diagnostic adds one to numerator and denominator. It does not give a goodness-of-fit test with guaranteed calibration after fitting and selection. Relative likelihood can favor an inadequate law. The simulation draws random ideal flagged prefixes and does not condition on actual theorem identities.
* The independence checks use 19,999 randomizations plus the observed arrangement, preserving totals separately for fresh and ending outcomes at each prefix. Ending order is S,T within each comparison. We assess centered lag-one products, same-time fresh/ending products, within-pair products, role asymmetry and associations with first segment slot. Compare absolute deviations from the permutation average. Conditional effects and limited counts reduce sensitivity. Uniform checks correlate the first 64 reserved uniforms from each arm at every common-depth step. Identical output strings can occur under independent draws. The first-token comparison uses the sum of squared probabilities under each saved top-20 distribution after truncation.
* At planned sample size $N$ and allowable flags $j$, the idealized full-information count ceiling at fixed retention probability $v$ is $P(\mathrm{Bin}(N,v)\le j)$. Solve for the largest $v$ attaining .80 and divide by the assumed gate probability to obtain a required clearance fraction. Historical incidence, even scaled by $2/1.5$, is a noisy planning input biased by stopping and unknowns. Depth-16 scenarios do not bound the performance of deeper queues. There are too few deep flags to validate 32- or 128-step power.
* The secondary 100,000-heartbeat check reruns unique resource-failure endpoints only, using the same guarded parser and secondary checks for newly accepted proofs. It holds all other labels and the old flag set fixed. This is a sensitivity analysis of measured paths. Estimating a changed workload target would also require rescreening under that verifier.

## Coverage after the additional step-32 audit

The common-depth analysis conditions only on the planned first 16 comparisons. The initial deeper paths formed a random subset. The [later extension](TAIL.md) supplied the missing comparisons for every remaining survivor up to 32. Early clearances are absorbing. Therefore first passage through step 32 is observed for the whole saved cohort, including those which did not require later calls. One cannot average all late outcomes as though all prefixes had been sampled equally. There is still no measurement of post-32 clearance among the surviving flags. All intervals remain descriptive in light of this exploratory design.
