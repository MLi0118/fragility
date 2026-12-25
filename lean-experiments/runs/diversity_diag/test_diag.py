import unittest,itertools,csv
import numpy as np
from harvest import OUT,load,config
from metrics import analyze,edit,corpus,audit
from rank import random_base,run,policies,eligible,exact,cost
from diagnose import test as paired

def fixture(y):
    ds=[dict(raw=r,ok=int(a),n=n,status='solved' if a else 'malformed',value=-n) for r,a,n in
        zip(['rw [a]','rw [a] -- retry','rw [b]','linarith','simp'],y,[2,3,5,7,11])]
    return next(corpus({'p':ds}))[1]

class Check(unittest.TestCase):
    def test_lexical(self):
        a=analyze('  -- Plan: foo\n intro x\n /- /- hi -/ -/have h := by rw [x] <;> linarith\n```<|im_end|>')
        self.assertEqual(a[0],analyze('intro x\nhave h:=by rw[x]<;>linarith')[0])
        self.assertEqual(a[1],('intro','have','rw','linarith'))
        self.assertIn('"--"',analyze('trace "--"')[0])
        self.assertEqual(analyze('sorry<｜end▁of▁sentence｜>')[3],.5)
    def test_edit(self):
        gen=np.random.default_rng(42)
        for _ in range(100):
            a,b=[tuple(gen.integers(0,10,size=int(gen.integers(0,100)))) for i in range(2)]
            row=list(range(len(b)+1))
            for i,x in enumerate(a):
                nxt=[i+1]
                for j,y in enumerate(b):nxt.append(min(row[j]+(x!=y),row[j+1]+1,nxt[-1]+1))
                row=nxt
            self.assertAlmostEqual(edit(a,b),row[-1]/max(1,len(a),len(b)))
    def test_expectations(self):
        for y in itertools.product(range(2),repeat=5):
            q=fixture(y)
            totals=np.zeros((5,4))
            for seq in itertools.permutations(range(5)):
                for k,i in enumerate(seq):
                    totals[k:]+=np.r_[q.y[i],cost(q)[i]]/120
                    if y[i]:break
            np.testing.assert_allclose(totals,[random_base(q,b) for b in range(1,6)],atol=1e-9)
            np.testing.assert_allclose(totals,exact(q,5,next(policies(q))),atol=1e-9)
    def test_dedup(self):
        q=fixture([0,0,1,1,0])
        p={p[0]:p for p in policies(q)}
        self.assertEqual(eligible(q,np.arange(1,5),[0],p['norm_dedup']).tolist(),[2,3,4])
        self.assertEqual(eligible(q,np.arange(1,5),[0],p['skeleton_dedup']).tolist(),[3,4])
        self.assertEqual(eligible(q,np.array([1]),[0,2,3,4],p['skeleton_dedup']).tolist(),[1])
        self.assertEqual(audit(q)['earlier','norm'].tolist(),[1.,0.,0.,0.])
        self.assertAlmostEqual(run(q)[1]['far_tfidf'][0],.4)
    def test_labels_do_not_change_ranking(self):
        a,b=fixture([0,0,1,1,0]),fixture([0,1,0,0,1])
        for x,y in zip(policies(a),policies(b),strict=True):
            for used in ([],[0]):
                left=np.arange(len(used),5)
                np.testing.assert_array_equal(eligible(a,left,used,x),eligible(b,left,used,y))
    def test_permutation(self):
        self.assertEqual(paired([0,0])['p'],1.)
        self.assertEqual(paired([1]*5+[0])['p'],.0625)
    def test_archive(self):
        pools=load()
        self.assertEqual(sum(len(ds) for name,groups in pools.items() if not config[name][-1] for ds in groups.values()),3690)
        for c,n,m in [('3B.restart',44,5),('3C',400,2),('4.goedel',240,2),('4.deepseek',240,2),('4.portfolio6',240,6)]:
            self.assertEqual(len(pools[c]),n)
            self.assertTrue(all(len(ds)==m for ds in pools[c].values()))
        with (OUT/'oracle.csv').open() as f:
            self.assertEqual({r['corpus']:int(r['oracle']) for r in csv.DictReader(f) if r['cut']=='768'},
                             {'3C':582,'4.goedel':327,'4.deepseek':353})
        with (OUT/'policies.csv').open() as f:
            for r in csv.DictReader(f):
                if not r['solves']:continue
                self.assertAlmostEqual(float(r['solves']),int(r['n'])*float(r['rate']))
                if r['policy']!='passM':self.assertLessEqual(float(r['mean_calls']),int(r['B'])+1e-8)
if __name__=='__main__':unittest.main()
