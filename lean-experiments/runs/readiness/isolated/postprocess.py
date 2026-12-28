import subprocess,os
from protocol import *
from inspect_runs import past,audit
def launch(name,tag):
    with (D/(tag+'-'+name+'.log')).open('w') as fh:
        return subprocess.Popen([sys.executable,'-B','-u',str(D/(name+'.py')),tag],cwd=D,stdout=fh,stderr=fh)
seen=past()
for tag in SET:
    while not (D/(tag+'-results.json')).exists():
        if (D/(tag+'-report.log')).exists() and 'Traceback' in (D/(tag+'-report.log')).read_text():raise RuntimeError(tag)
        time.sleep(20)
    processes=[launch(name,tag) for name in ['lower','controls','rational']]
    audit(tag,seen)
    for p in processes:assert p.wait()==0,p.args
    print('completed',tag,flush=True)
