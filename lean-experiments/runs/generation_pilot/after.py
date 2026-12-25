import time
from gen import *
def done(name):
    return all((D/'search'/(r['key']+'.json')).exists() for r in read(D/(name+'_plan.json')))
if __name__=='__main__':
    while not (done('search') or done('exit')):time.sleep(3)
    subprocess.run([sys.executable,'claims.py'],check=True)
