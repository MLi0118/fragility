from score import *
from after import done
import subprocess,time,sys
def wait(condition):
    while not condition():time.sleep(3)
def call(file):
    subprocess.run([sys.executable,file],check=True)
if __name__=='__main__':
    wait(lambda: all(done(n) for n in ('search','exit','claims','replica','reclaim')))
    early(['exit','reclaim','claims','replica'])
    completed(['search','reclaim','claims'])
    call('gate.py')
    print('scored symbolic and learned',flush=True)
    wait(lambda:len(list((D/'raw').glob('*.json')))==40)
    time.sleep(1)
    call('fresh.py')
    fresh()
