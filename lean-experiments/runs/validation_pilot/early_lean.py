"""Use idle verifier capacity for DeepSeek while Goedel rechecks run.
The main checker will skip already completed endpoints. Only publish atomic
results while the main checker has yet to start DeepSeek.
"""
from check_lean import *
import check_lean
folder=out/'deepseek'/'verified'
single_save=check_lean.save
def publish(p,x):
    if (out/'goedel'/'audit').exists() and 'goedel audit finished' not in (out/'check.log').read_text():
        if not p.exists():single_save(p,x)
if __name__=='__main__':
    check_lean.save=publish
    run('deepseek','verified')
