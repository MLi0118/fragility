"""Verify model weights, Lean, and the local execution sources before launch."""
from setup_dev import *
from phase4 import DEFAULT, DS, sha
import subprocess,importlib.metadata as md,sys

def compute():
    pilot=HERE.parent/'validation_pilot'
    expected=read(pilot/'digests.json')
    artifacts={}
    for key,prior in expected.items():
        if key in ('freeze.py','check_lean.py'):continue
        if key.startswith('goedel/'):path=DEFAULT/key.split('/')[1]
        elif key.startswith('deepseek/'):path=DS/key.split('/')[1]
        elif key in ('sample_gpu.py','protocol.json'):path=pilot/key
        else:path=ROOT/key
        actual=sha(path)
        if actual!=prior:raise ValueError(key)
        artifacts[key]=actual
    for p in ['runtime/.lake/build/lib/Mathlib.olean','phase3c_policy.py','collect_attempts.py','hierarchy.py','dataset.py','workbook.py']:
        artifacts[p]=sha(ROOT/p)
    for p in ['fixed.py','judge.py','policy.py','live.py','guard.py','pins.py','run_study.py','review_study.py','setup_dev.py','population.json','DESIGN.md']:
        artifacts['study/'+p]=sha(HERE/p)
    return dict(files=artifacts,lean=subprocess.check_output(['lean','--version'],cwd=ROOT/'runtime',text=True).strip(),
         python=sys.version,versions={k:md.version(k) for k in ['torch','numpy','transformers','tokenizers']})

def check():
    pins=read(HERE/'lock.json')
    if compute()!=pins:raise ValueError('Changes to frozen protocol or environment')
    print('verified executable and model digests',flush=True)
if __name__=='__main__':
    if sys.argv[1:]==['--freeze']:commit(HERE/'lock.json',compute())
    else:check()
