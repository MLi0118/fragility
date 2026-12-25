from pool import *
if __name__=='__main__':
 z=rows()
 print('targets',len(z))
 write(W/'targets.json',z)
 verify([(r['statement'],body(h)) for r in z for h in [[],simple(r)]])
