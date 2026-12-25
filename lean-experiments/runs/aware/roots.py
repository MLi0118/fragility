from check import *
if __name__=='__main__':
    # Complete the from-scratch baseline even for easy tasks with no failed samples.
    ss={r['s'] for r in archived()}
    req={r['s'] for r in archived() if not r['raw']}
    print('additional root checks',len(ss-req),flush=True)
    batch([(s,ROOTBODY) for s in ss-req],1)
