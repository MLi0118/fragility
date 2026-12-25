# Validation snapshot

The validation index and 244 Lean declarations come from
[yangky11/miniF2F-lean4](https://github.com/yangky11/miniF2F-lean4/tree/main/MiniF2F/Valid).
Only the Valid index and declaration files are stored here. Source digest checks in
dataset.py pin this snapshot. The loader requires the expected Mathlib header and
terminal placeholder, removes the placeholder and unlimited heartbeat setting,
and disambiguates π as Real.pi for the local Lean version. This applies to five
real-valued declarations, four of which were rejected for ambiguity before normalization.
The shared REPL imports Mathlib. Each theorem keeps the source open declarations.

The order is ascending SHA-256 of "pilot:" followed by the theorem identifier.
The first 30 form the intended pilot. The five development folds in folds.json
use that order modulo five, assigned before any fit. Keep all attempts, prefixes
and continuations together by problem_id. Fit dimensionality reduction, learned
predictors, calibration and thresholds only inside the training portion of a fold,
using inner problem-grouped splits. Any model evaluation here is exploratory.
The final benchmark is excluded. This design cannot rule out pretraining exposure
or mathematical overlap across datasets.
