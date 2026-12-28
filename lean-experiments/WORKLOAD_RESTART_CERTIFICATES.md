# Workload guarantees for restart with few generations per theorem

Theory and study design · 25 December 2026 · Companion to [the fixed-theorem derivations](COST_AWARE_RESTART_THEORY.md)

**Recommendation.** Measure the probability of an exclusive alternative success over independently sampled theorems. For one full restart versus two suffix retries this needs at most four generations per theorem, including the original. An exact one-sided test then certifies a bound on the average advantage of every selector of those actions. It may be loose, even with infinite data. All numerical values below are from binomial formulas or constructed examples. No proof generation or archive rescoring was performed.

## 1. Target

Sample a theorem T independently from the target workload and generate an original proof. Let F denote original failure and H the information available after that attempt, including T, proof text and diagnostics. All policies stop on an original success. The initial cost is sunk at the decision. Let R denote the reference retry procedure and let A(H) be a prespecified menu of affordable actions including R. Let s_a(H) be the true conditional probability that action a solves the problem within the remaining budget. Define

    G = E[1_F (max_a s_a(H) − s_R(H))].

G is an absolute gain over the full workload. For any policy selecting from the menu using H, even one that knows the true conditional probabilities, expected coverage improvement is at most G. The average gain conditional on an initial failure is G/P(F), with its own sample size. Neither claim applies to every theorem. Report important subgroups separately.

For exact suffix resampling let q_T be fresh failure probability on T and X_j the failure probability at original prefix j. For k restarts versus m suffixes,

    G = E[1_F (q_T^k − X_j^m)_+].

The positive part is inside the expectation. Substituting benchmark-average rates into the single-theorem result is invalid. A workload evenly split between q=0 and q=1 has E[q²]=1/2 while E[q]²=1/4.

## 2. A guarantee without estimating individual probabilities

### Theorem A. Conditional coupling and exclusive successes

Given H on a failed original, construct potential retry outcomes Y_a in {0,1} with the correct conditional marginal for each action. Dependence across arms is allowed. Define

    W = 1_F · 1{Y_R=0} · 1{some Y_a=1}.

For every such coupling, G ≤ E[W] = π.

**Proof.** Conditional on H, the probability of any success is at least the largest individual success probability. Since R is included, subtracting reference success gives exactly the conditional probability of W on F. Average.

**Sharpness and slack.** The infimum over all conditional couplings equals G. With a shared uniform U, the mathematical coupling Y_a=1{U≤s_a(H)} attains equality. It requires unknown probabilities, so it is not a proposed implementation. For two conditionally independent actions the slack is exactly

    π−G = E[1_F min(s_R,s_A) (1−max(s_R,s_A))].

If both options succeed with probability 1/2 after every failure, G=0 but independent draws give π=P(F)/4. More theorems cannot close this gap. Paired seeds can help or hurt. Preserve each arm's law, including independence of draws within the arm. Freeze the coupling before evaluation.

**Protocol for k=1 and m=2.** Specify the cut and cost rule in advance. If two suffix charges equal one restart charge the two pure choices exhaust the meaningful options at this single cut.

1. Draw an original. If it passes, record W=0.
2. After failure draw an independent restart. If it passes, record W=0.
3. Otherwise draw a fresh suffix from the original cut. On success record W=1. Otherwise draw a second independent suffix there and set W to its outcome.
4. Keep every original theorem in the denominator. The extra draws are diagnostic work. A deployed policy receives only the original plus its chosen action.

With independent streams the expected number of calls is

    1 + E[q_T] + E[q_T²] + E[1_F q_T X_j] ≤ 4.

At full cost c and suffix cost c/2 this is at most 3c in audit compute versus 2c in deployment. Charge prefill, cache and verification explicitly. If a proof terminated before the cut use an absorbing state. Do not drop difficult cases. An unresolved audit outcome may conservatively be counted as W=1 and must be disclosed.

Skipping alternative draws after successful restarts precludes an unbiased estimate of the alternative's own coverage. To measure net gains, evaluate both arms or use an appropriate randomized sampling design.

### Many cuts and mixed schedules

For integer allocations of charges over restarts and original-path suffixes, draw k independent fresh streams and up to m_j independent suffixes per cut j, all conditional on the same original. Each allocation uses the first n_j draws of each stream. Use independent streams across cuts if a schedule mixes them. Stop the audit when the reference succeeds or any affordable alternative succeeds after the reference fails. If every pure maximum is feasible the union reduces to checking whether any suffix succeeds. This costs at most 1+k+sum_j m_j calls. The binary test has no extra multiplicity factor for the number of schedules. More arms can still increase π and make the certificate loose.

This controls allocation adapting to previous misses when costs are deterministic, all available states are the original prefixes, and new trials remain independent conditional on that path. With true probabilities known, induction on remaining budget reduces the oracle to minimizing the failure product over feasible counts. Branching off newly generated retry states is excluded. Additional stand-alone repair methods can be included as arms with their actual budgeted outcomes. The guarantee then covers selection among those arms, not arbitrary unseen methods.

## 3. Exact finite-sample inference

For N independent, identically sampled theorem units with independent simulation across units, S=sum W_i is Binomial(N,π). Let U_α(S,N) be the one-sided Clopper–Pearson upper limit, equal to one if S=N and otherwise solving

    sum_{i=0}^S choose(N,i) U^i (1−U)^(N−i) = α.

With probability at least 1−α, every allowed policy's workload gain is ≤G≤π≤U. Certify a prespecified margin δ when the binomial CDF at δ evaluated at S is at most α. With S=0,

    U = 1−α^(1/N),       N_min = ceil(log α / log(1−δ)).

Let c_N be the largest count whose CDF at δ is ≤α, or −1 if none exists. At true exclusive-event rate π, power is BinomialCDF(c_N;N,π). π differs from actual improvement. The following are fixed-sample calculations at one-sided 95% confidence. The last two columns give the first N reaching 80% power at the indicated rates with the qualifying count in parentheses.

| Margin δ | Minimum N if S=0 | π=δ/4 | π=δ/2 |
|---:|---:|---:|---:|
| 0.5 pp | 598 | 1,549 (≤3) | 3,885 (≤12) |
| 1 pp | 299 | 773 (≤3) | 1,941 (≤12) |
| 2 pp | 149 | 386 (≤3) | 969 (≤12) |
| 3 pp | 99 | 257 (≤3) | 645 (≤12) |

For δ=2 pp these alternative designs illustrate the discreteness of exact tests. They are not interim stopping rules.

| N | Largest S | Upper limit at largest S | Power at π=0.5% | Power at π=1% |
|---:|---:|---:|---:|---:|
| 120 | None | Even zero insufficient | 0% | 0% |
| 240 | 1 | 1.961% | 66.2% | 30.7% |
| 400 | 3 | 1.927% | 85.8% | 43.2% |
| 969 | 12 | 1.999% | 99.9% | 82.1% |
| 1,200 | 15 | 1.918% | >99.9% | 84.6% |

There is no unique required N without a power target and plausible π. If π≥δ a valid test based on this witness certifies with probability at most α. For π≤ρδ, 0≤ρ<1, a conservative analytic rule uses a count threshold Nδ(1+ρ)/2. Multiplicative Chernoff bounds give both errors ≤η for N≥8 log(1/η)/[δ(1−ρ)²]. Exact tests are typically cheaper. For fixed ρ the linear dependence on 1/δ is intrinsic to rare-event sampling. At π=δ the zero count alone has probability (1−δ)^N.

**Breadth matters.** Even if each sampled theorem could be evaluated perfectly, suppose most types have zero gain and a fraction δ/γ have gain γ>δ. Missing all helpful types has probability (1−δ/γ)^N. If a rule always certifies on the all-zero population, uniform validity requires that probability to be ≤α at the boundary, by a limit from above. Extra draws on the same few theorems cannot replace coverage of independent types.

## 4. Fewer suffixes per theorem

### Theorem B. A sparse staged bound

Run the k-restart reference. Let D be the event that both the original and all k restarts fail. With independent reference and suffix streams, probe just r suffixes at the original cut on D, where 1≤r≤m. Write d=P(D), e_r=P(D and any of those r suffixes succeeds). Then for the choice between k restarts and m suffixes,

    G ≤ d [1−(1−e_r/d)^(m/r)] ≤ 1−(1−e_r)^(m/r) ≤ (m/r)e_r.

Define the first expression as zero for d=0. Indeed (q_T^k−X^m)_+ ≤ q_T^k(1−X^m). Under D use Jensen on the concave function h(y)=1−(1−y)^(m/r) with y=1−X^r. Averaging over D and its complement yields the second inequality. This uses same-theorem joint events before taking averages. The same upper bound holds for any mixture of up to k restarts and m suffixes from that one cut because q_T^i≥q_T^k for i≤k.

A one-sided binomial limit U for e_r yields G≤h(U). To certify δ test e_r against 1−(1−δ)^(r/m). To use d separately, take simultaneous upper limits for d and e_r, clip the latter at the former and apply the first bound, which is increasing in both arguments on its domain.

Example with k=1, m=2, r=1, δ=2 pp and α=5%. Up to three generations per theorem suffice for the measurement. The exact event threshold is 1−sqrt(0.98)≈1.005%. With no events one needs 297 theorems versus 149 for the two-suffix audit. The fourth generation in the latter is only needed after three misses. Minimizing calls per theorem need not minimize total compute.

### Theorem C. One shallow probe for a nested menu

For predetermined nested depths 1 to J on the original full path with exact base-law suffixes, write Z=min_j X_j and M=maximal affordable number of suffix draws over all schedules. Use independent reference trials. On D ask for a single suffix at the **earliest allowed cut** and let e=P(D and that suffix passes). Even an oracle choosing mixed schedules satisfies

    G ≤ ∫_0^1 M u^(M−1) min{d, e/(1−u)} du
      ≤ min{d, M e [1+log(d/e)]}.

Use the continuous limit at e=0 and assume M≥1. The bound does not multiply by the number of cuts. It can nevertheless be much looser than a full audit.

Proof. A feasible schedule's miss probability is at least q_T^k Z^M. Thus G≤E[1_D(1−Z^M)]. Conditional on the theorem and D, the path law is the law given original failure. Under it 1−X_j is a nonnegative supermartingale by size weighting. Explicitly, the conditional expectation of X_next under failure is the original conditional second moment divided by current X, at least current X. This holds almost surely under failure. The same holds after mixing theorems when T is in the filtration. The maximal inequality gives P(D,Z≤u)≤min{d,e/(1−u)}. Integrate using 1−Z^M=∫_Z^1 M u^(M−1) du. The second bound replaces u^(M−1) by one. Use d=1 and a binomial upper limit on e for a simple confidence guarantee. For M=0 gain is zero.

## 5. Identification limits and tightening a loose certificate

A one-probe study cannot always decide even with infinitely many independent problems. Fix q=1/2, a=3/4, k=1 and m=2, where a is one suffix's miss rate after failure. The two latent prefix laws in [Section 4](COST_AWARE_RESTART_THEORY.md) produce the same binary observations with one suffix, even with any number of fresh restart outcomes. The perfect selector has gain zero under one and 7/48 under the other. This impossibility concerns those outcome summaries. Additional informative features or repeat probes of the same prefix may differentiate the laws.

**First tightening.** Repeat each budgeted arm h times conditionally independently given H. Form the per-theorem bounded statistic V_h=1_F(max_a mean(Y_a)−mean(Y_R)). By conditional Jensen E[V_h]≥G. The expected slack is at most P(F) sqrt(log A/(2h)) for at most A arms by the sub-Gaussian maximum bound. A one-sided Hoeffding bound adds sqrt(log(1/α)/(2N)) for the outer mean. For h=1 use the exact binary test. For h>1 a bounded-mean betting method may be much tighter than Hoeffding. Fixed h gives a guarantee without a bias correction because the bias is in the safe direction. The worst-case slack explains why high uniform precision in near-ties can require many repetitions. Repeating only on difficult cases needs a valid design, for example an independent pilot for deciding h followed by fresh scoring draws.

**Sharper population bounds.** With one original, one fresh retry and two suffixes sampled on all original failures, the joint count law identifies mixed moments E[1_F q_T^i X^j] for i≤1, j≤2 using distinct draws. To upper-bound the two-option oracle, use a polynomial in q and X in this span that dominates (q−X²)_+ pointwise. The gated event uses the polynomial q(1−X²). Tighter majorants can use the martingale constraint E[X|T]=q and more moments. Choose a valid majorant on separate development data and bound its expectation on held-out data, or simultaneously cover all estimated cell probabilities. The gated design does not identify all these cells.

## 6. Design safeguards

- A random workload of independent theorem units justifies the binomial calculation. Fixed lists, fixed strata, sampling without replacement and correlated families need their own analysis. To use the simple design sample independent families and a theorem within each with probabilities targeting the intended workload. Uniform families and uniform theorems are different targets. For prespecified strata use simultaneous limits within strata and combine with fixed weights.
- Never count reverse replay orders, models, depths or siblings as new theorem units. Multiple model/budget claims need joint error control if reporting individually or choosing among them. Testing a single global claim that all prespecified cells pass is an intersection-union test. Requiring each cell to pass its level-α test is valid for that conjunction without independence. This does not give simultaneous individual intervals.
- For conditional recovery, fixed N original draws give a random number of initial failures. Conditional on that count use the binomial bound among failed originals, not just D. For a conditional margin plan for enough failed originals. Screening problems on failure changes the theorem distribution.
- These are fixed-N tests. To permit early stopping, prespecify error spending over looks or use a valid confidence sequence. Do not repeatedly check the same nominal interval and stop when it crosses the target.
- Fixed-cost assumptions apply to the suffix model. The direct union event also works for actual timed policies if each arm has the correct budgeted distribution including cache, prompt, hardware and verifier accounting. Audit overhead is separate.
- A high exclusive-success rate is inconclusive. To establish that an actual policy beats restart use paired gains on independent problems including losses. The staged design alone is one-sided.

## 7. Recommendation and related methods

For a first prospective comparison prespecify one workload, one model, one cut, one fresh restart versus two suffix retries if affordable, and a substantively meaningful one-sided margin. A 2 pp example at N=400 accepts at most three witnesses. Its power is 85.8% if the witness rate is 0.5%, and 43.2% at 1%. A small independent development pilot can assess cost and flag frequent exclusive successes. Do not assume archived live-only decisions estimate this probability. No run has been started.

[Exact binomial confidence limits](https://itl.nist.gov/div898/software/dataplot/refman2/auxillar/exacbici.htm), [Learn then Test](https://arxiv.org/abs/2110.01052), and [bounded-mean betting](https://arxiv.org/abs/2010.09686) are established tools. [Multilevel Monte Carlo for value of sample information](https://arxiv.org/abs/1909.00549) studies nested maxima and the cost of replication. [What Fixed-Rollout pass@k Evaluations Can Identify](https://arxiv.org/abs/2609.09245) illustrates the finite-moment limitation. [Local Phase 4](PHASE4.md) already used an exclusive-success upper bound on a recorded action menu. The potential advance is a theory of how much adaptive repair can be certified across heterogeneous problems at specified probe cost, including a depth-uniform sparse bound. The binomial procedure and generic hindsight inequality are not novelty claims.
