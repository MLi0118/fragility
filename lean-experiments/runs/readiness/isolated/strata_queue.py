"""Wait without allocating device memory and run one pinned generator at a time."""
from pathlib import Path
import datetime,subprocess,sys,time,fcntl
D=Path(__file__).resolve().parent
def stamp():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def available():
    cmd=['nvidia-smi','--query-gpu=memory.free','--format=csv,noheader,nounits']
    return int(subprocess.check_output(cmd,text=True).strip())
with (D/'strata-queue.lock').open('a') as f:
    fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
    for tag in ('sd',):
        while not (D/'gm'/'done.json').exists():time.sleep(30)
        if (D/tag/'done.json').exists():continue
        while True:
            free=available()
            print(stamp(),tag,'free MiB',free,flush=True)
            if free>=19500:break
            time.sleep(75)
        (D/tag/'start').touch()
        print(stamp(),tag,'start',flush=True)
        with (D/(tag+'-gpu.log')).open('a') as out:
            subprocess.run([sys.executable,'-B','-u',str(D/'strata.py'),'gpu'],stdout=out,stderr=out,check=True)
        print(stamp(),tag,'complete',flush=True)
