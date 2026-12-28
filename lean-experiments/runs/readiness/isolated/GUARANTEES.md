# Verification notes for the isolated study

These are technical checks and derivations for the recorded analyses. The formulas are conditional on the sampling and verification model. No claim of independent human review or proof assistant certification.

## Target and measurement law

Let q be failure probability on a fixed theorem for a fresh capped completion. Given the actual nested token prefixes of the original, let Z and X be the conditional failure probabilities from tokens 64 and 128 respectively. Include the entire state needed to resume the fixed decoder. Extend early terminal states by absorption. Then

    E[X | earlier state] = Z,        E[Z | theorem] = q.

After observing failure the oracle chooses once among a new 256-token proof, two independent 128-token endings or one 192-token ending. The last action forfeits 64 tokens. The outcome of each retry remains random when it chooses. Its advantage over always restarting per original draw is

    G = E[X (q − min(q, X², Z))].

Drop Z for the midpoint version. The leading X integrates the original failure event, since all action risks given the prefixes are unchanged by the realized original ending. Even a policy seeing that ending is covered under this assumption. Replacement at a terminal prefix cannot help and is harmless in this expression. The theorem excludes editing, recutting after observing a retry, learning a new sampler, reusing leftover budget or accessing retry randomness before acting. The decoder, prompt distribution and capped verifier define the target. Neither the bound nor an empirical rate refers to uncapped mathematical validity.

Assume iid theorem draws with replacement and iid ideal potential generations across draws. Within a draw, conditional on both original prefixes, require mutually independent fresh, midpoint and early draws with failure probabilities q, x and z. The original ending belongs to the midpoint group. All calls must have the same conditional laws under arbitrary order, gate decisions, batch companions and slots. The nested identities require the earlier sampler to regenerate all later segments with the original law. The analysis uses a fixed binary grade with correct resolved outcomes. Missingness may depend on the realized tokens. Shared model weights, fixed geometry and distinct pseudorandom seeds are consistent with this model but cannot prove it.

## Sharp per-theorem ceilings

The nested identities imply a worst-case gain for an entire theorem far smaller than the trivial bound 1. This is a property of the action space, independent of the estimator. The derivation also identifies extremizers. All probabilities below are in units from 0 to 1.

For fixed q maximize gain by minimizing the expected loss E[X min(X²,Z,q)], since E[X] = q. At Z = z set c = min(z,q). For a random X of mean z the minimum of E[min(X³,cX)] is the lower convex envelope of the two curves, evaluated at z. Define a(r) = 3r² − 2r³ and take r in [0,1] with a(r) = c. The envelope is

    z³                                    when z ≤ r,
    c z − 2r³(1 − z)                      when z ≥ r.

Indeed the second line is tangent at r to the cubic and passes through (1,c). It is below c z. For z ≤ r the cubic is below c z as r² ≤ c. Convexity gives the lower bound. A point mass at z or a mix of r and 1 of mean z attains it, proving sharpness.

For the midpoint choice alone use c = q throughout and evaluate at z = q. Thus for q ≤ 1/2 the maximum is q²(1−q), at most 1/8. Otherwise the maximum is 2r³(1−a(r)) with q = a(r). Differentiation gives 6r²(r−1)(4r²−r−1), so r = (1+√17)/8 maximizes this branch. The global midpoint ceiling is **0.15492108736** to the shown precision.

For the expanded choice we must minimize the expected envelope over Z of mean q. When q ≤ 1/2 the envelope at any z is the same as for constant c = q, since z ≤ q implies z ≤ a⁻¹(z). It is convex and the same q²(1−q) result follows. For q > 1/2 the envelope on [0,q] is a convex function D with

    D(z) = z³                                            for z ≤ 1/2,
    D(a(r)) = a(r)² − (1−a(r)) 2r³                       for r ≥ 1/2,
    D′(a(r)) = 5r² − r                                   for r ≥ 1/2.

The derivative agrees at the join and increases. On [q,1] the original envelope is a straight line to (1,q). Find a tangent from (1,q) to D by choosing a = a(r) with Q(r) = D(a)+(1−a)D′(a) = q. Q increases from 1/2 to 1 on this branch, with derivative (r−1)²(2r+1)(10r−1). Also Q−a = r(r−1)²(2r−1)(2r+1) ≥ 0. The tangent therefore contacts D by q, lies below D at q, and lies below the entire right line since both end at (1,q). Following D through a and the tangent thereafter gives a convex minorant attained by mixing Z = a and 1 with mean q. Given Z = a mix X = r and 1 with mean a. Given Z = 1 take X = 1. Conditional Bernoulli grades realize the law.

Subtracting this minimum loss from q² gives the sharp maximum for fixed q,

    (1 − Q(r)) (5r² − r − Q(r)).

Its derivative factors as r²(r−1)²(2r+1)(10r−1)(8r³−16r²+2r+3). The cubic decreases through zero exactly once on [1/2,1], at r ≈ .6195616391. This gives q ≈ .7239365472 and a ≈ .6759241949. The global expanded ceiling is **0.15895317776** to the shown precision. The ceilings have different extremizing laws. Their difference does not bound the incremental value of adding the early action.

[Exact polynomial checks and rational enclosure](ceiling.py) · [Results including independent grid optimization](ceiling.log). The grid search uses two successive maximizations over all two-point supports straddling the required mean. At a fixed finite grid an extremal distribution needs at most two atoms because mass and mean give two equality constraints. The grid checks illustrate sharpness and the analytic argument proves it on the continuum.

For omitted population mass ρ fixed before sampling and measured conditional gain g on the rest, the full gain lies between (1−ρ)g and (1−ρ)g + ρC, with C = .158954 rounded outward. Both directions are attainable up to rounding. The omitted part need not resemble the sampled part. The follow-up uses ρ = 2/242, so those statements contribute at most .131367 percentage points. At the two-point null the sampled mean must be at least .01884205. This also yields a worst-case transfer bound for any distribution change of total variation δ on the same theorem space with the same kernels, since every conditional gain is in [0,C], so the change in gain is at most Cδ. A new decoder can change the conditional gains themselves.

## Expanded upper estimator

At depth t let m=t+1 and M=2t+4. Potential totals k,h,l count failures in m fresh, M midpoint and m early samples. The gate requires the first fresh failure and either a mixed initial four midpoint endings or four failures with a successful first early sample. Hypergeometric conditioning on the totals gives

    V = (k/m)[1 − choose(M−h,4)/choose(M,4) − (l/m) choose(h,4)/choose(M,4)].

The probe order is free given the same potential draws. Use zero off the gate. For a bounded table y of numbers in [0,1], the conditional expectation over assignments is Vy. Two unbiased signed contrasts for the two retry advantages are

    d = kh/(mM) − choose(h,3)/choose(M,3),      e = h(k−l)/(mM).

The original closed table uses max(0,d,e)/V with zero on null cells. See the [gate proof](../extension/CHECKS.md). The new test instead requires both Bernstein polynomials with coefficients Vy−d and Vy−e to be nonnegative on the unit cube of q,x,z. Nonnegative coefficients after degree elevation suffice because the basis is nonnegative. This implies E[gate × y | q,x,z] ≥ max(0,x(q−x²),x(q−z)), using y ≥ 0 as the third comparison. The expectation of a maximum is not replaced with the maximum of empirical marginal rates.

For a coordinate with original degree m, the elevation to n maps coefficient i to output j with weight choose(j,i) choose(n−j,m−i) / choose(n,m). Equivalently multiply unnormalized coefficients by the coefficients of (p+1−p)^(n−m). Re-elevation is a convex average, so the feasible regions expand monotonically along componentwise ordered degrees. A fitted table need not improve on every distribution. At depth eight we used degrees 36,20,36 and at sixteen used 51,36,51. Fixing the midpoint degree permits independent optimizations by h. All published decisions use integer table entries at scale 10⁸ validated after rounding. [Dual check](dual.log) · [Depth-16 verification](strata-freeze.log).

The depth-eight objective uses the historical weights c from shape.py and per-cell cost y−.12 min(y,1−y), an efficiency heuristic. Splitting y into two [0,.5] pieces gives costs .88c and 1.12c. For Ay ≥ b and any nonnegative multiplier λ a lower bound on the minimum is

    bᵀλ + .5 Σᵢ [min(0,.88cᵢ−(Aᵀλ)ᵢ) + min(0,1.12cᵢ−(Aᵀλ)ᵢ)].

This follows by minimizing the relaxed linear function over both boxes. The stored rounded dual and exact binary64 objective inputs give a rational gap below 2.57 × 10⁻⁹. The historical objective drops 3.30% relative to the closed table. This certifies near-optimality only for that linear program. Other gates, degrees, nonlinear scores, nested-law constraints and actual power remain outside the optimization.

For midpoint only, the original score's mean bounds twice the midpoint gain. The same proof applies with V restricted to mixed screens and the single contrast 2d. Repeated exact one-degree elevation gives 2,997 nonnegative constraints. See [earlier derivation](../extension/CHECKS.md).

## Lower estimator

Hold back the original midpoint indicator, two additional midpoint indicators, one fresh and one early indicator. From remaining counts estimate the three failure rates by fresh and early sample fractions and the fraction of unordered midpoint pairs that both fail. Choose the better eligible alternative only if its estimated advantage over restart strictly exceeds a fixed gap. With failure indicators use the payoff

    original × (held-out fresh − held-out chosen action).

The held-out midpoint action fails when both held-out midpoint indicators fail. Conditional on the prefixes, the rule is independent of the held-out outcomes. Its expected payoff cannot exceed the gain of an oracle knowing the true risks. This construction gives an oracle lower bound even though the rule uses additional measurement data unavailable to a deployed policy.

Average the payoff over assignments conditional on totals, then divide by V when triggered. At V=0 the conditional numerator is zero. Either h=0, or k=0 forces the selector to restart, or h=M and l=m force both alternatives to have estimated risk one. Hence the gated conditional expectation recovers the full payoff in expectation. Exact cell enumeration supplies each lower support −c. For example c=1,28/45,21/55 for the three expanded rules at depth sixteen. For null gain at most u and risk fraction r, each factor 1+r(Y−u)/(c+u) is nonnegative and has expectation at most 1 under the null. Independent products and a fixed average of the nine products retain the bound. Markov's inequality at threshold 1/α and inversion give the lower limit. Exact products verify each adjacent threshold. [Implementation](strata_report.py) · [independent hypergeometric check](intervals.py).

## Calibration and unresolved outcomes

For an upper score y on a fixed integer grid, the frozen independent ticket gives adjacent rounding to 0, 1/2 or 1 with mean y. Charge 0, 9 or 20. Under a null mean at least p, thin nonzero outcomes independently to mean p. This only lowers the total price. For p ≤ 1/2 any such three-point law of mean p is a mixture of a half-valued Bernoulli with hit probability 2p and a unit-valued Bernoulli with hit probability p. Conditional on j half-law components, the lower tail is

    Pr[9 Bin(j,2p) + 20 Bin(n−j,p) ≤ observed price],

with independent binomials. Maximizing over j bounds the unconditional tail for all mixing probabilities. This is conservative, since maximizing over the realized component count can cost power. The directional recurrences use nonnegative terms with outward fixed-point rounding and independent exact binomial mass-ratio checks. Each pointwise null test applies to its fixed boundary. Monotonicity gives the inverted limit. Bonferroni does not need independence between tests, including across depths on shared tickets.

The follow-up also has a secondary ticket-free sensitivity check. For a null mean at least p, average the products of 1+r(p−Y)/(1−p) at r=.25,.5,.75,.9. The same argument with reversed direction applies. This analysis was added after inspection.

Missing verdicts retain every possible gate. For a potential gate with missing inputs, complete all required probes. For an upper test take the largest attainable cell score. For a lower test take the smallest, including zero if gate failure is possible. Constrain absorbed continuations to the parent's grade. Allowing indistinguishable duplicates to vary individually can only widen the range. Under a coupling to ideal draws with correct resolved grades, every upper price increases or stays fixed and every lower betting product decreases or stays fixed. This permits arbitrary missingness without independent missingness assumptions. It cannot correct wrong resolved grades, altered sampling laws or unrecorded selection. Resource failures resolved by the fixed cap are treated as failures. Unresolved execution or inconsistent checks remain unknown.
