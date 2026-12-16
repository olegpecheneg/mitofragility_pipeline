import unittest
import random
from pathlib import Path
from fastscan import Solver, affected, ROOT, Stats
from diid import calculate_construct_energy
from paired_test import test_pairs as sign_test


class ScanTest(unittest.TestCase):
    def test_positions(self):
        for h,u,v in [(17,19,23),(50,50,50),(20,13,9)]:
            n=1450
            all_rows=[(c,k,l) for c in range(50,n-1150,h)
                      for k in range(c+1051,n-99,u)
                      for l in range(k+50,min(n-49,k+551),v)]
            for p in (0,49,50,51,100,101,1100,1101,1151,1200,n-1):
                expected=[(c,k,l) for c,k,l in all_rows
                          if any(start<=p<start+50 for start in [c-50,c+1,k,l])]
                self.assertEqual(list(affected(n,p,(h,u,v))),expected)

    @unittest.skipUnless((ROOT/'blocks.so').exists(),'Build blocks.so first')
    def test_random(self):
        rng=random.Random(9217)
        solver=Solver()
        for alphabet in ('ACGT','ACGTN'):
            for _ in range(15):
                a,b,c,d=[''.join(rng.choices(alphabet,k=50)) for _ in range(4)]
                windows=(a,b,c,d,a+'NNN'+c,d+'NNN'+b)
                ref=calculate_construct_energy('id',windows)[1]
                actual=solver.solve(a,b,c,d)
                self.assertEqual(actual[:5],tuple(round(100*ref[i]) for i in [0,1,2,6,7]))
                self.assertEqual(actual[2],min(actual[3:]))

    def test_histogram(self):
        s=Stats()
        for n in (-200,-100,100,200):
            s.add(-1000,-1000+n,())
        r=s.result()
        self.assertEqual((r['mad'],r['max_abs_w'],r['n']),(1.5,22,4))

    def test_sign(self):
        samples={i:dict(pos=i) for i in range(14)}
        data={i:{'Energy':dict(n=10,missing=0,max_abs_delta=int(i%2==0 and i<12))} for i in samples}
        pairs=[(i,i+1) for i in range(0,14,2)]
        r=sign_test(data,samples,pairs,'Energy','max_abs_delta')
        self.assertEqual((r['p_value'],r['tied'],r['informative']),(0.03125,1,6))
        with self.assertRaises(ValueError):
            sign_test(data,samples,pairs+pairs,'Energy','max_abs_delta')

class ModeTests(unittest.TestCase):
    def test_incompatible_options(self):
        import subprocess
        import sys
        for options in (["--mode", "fast", "--engine", "docker"],
                        ["--mode", "fast", "--count-only"],
                        ["--mode", "upstream", "--pairs"],
                        ["--mode", "diid", "--workers", "2"]):
            result = subprocess.run([sys.executable, str(ROOT / "pipeline.py"), *options],
                                    capture_output=True)
            self.assertEqual(result.returncode, 2, result.stderr)
