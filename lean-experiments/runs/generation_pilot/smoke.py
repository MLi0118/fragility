from verifier import Pool
from time import time
with Pool() as pool:
 for p in ('  solve | omega | ring | nlinarith','  first | (omega; done) | (ring; done) | nlinarith','  try simp at *\n  all_goals first | (positivity; done) | (omega; done) | (ring; done) | nlinarith'):
  t=time()
  print(pool.check('theorem algebra_test (a : ℝ) : a ^ 2 ≥ 0 := by',p,60),time()-t,flush=True)
