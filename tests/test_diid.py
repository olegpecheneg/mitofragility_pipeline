import unittest
import RNA
from Bio.Seq import Seq
from diid import combined, contacts, oriented_windows, single


def fold(a, b, c, d):
    return combined(a,b,c,d,a+"NNN"+c,d+"NNN"+b)


class DuplexTests(unittest.TestCase):
    def test_perfect_repeats(self):
        direct = "AGGTCGATGCCA"
        inv = "TCGGAATGCTGC"
        comp = lambda s: str(Seq(s).complement())
        windows = oriented_windows(direct, comp(inv), inv[::-1], comp(direct))
        a,b,c,d,x,y = windows
        self.assertEqual((comp(a)[::-1],comp(c)[::-1]),(b,d))
        energy, ni, nd, structure = combined(*windows)
        self.assertEqual((ni,nd),(12,12))
        self.assertEqual(energy,RNA.duplexfold(x,y).energy)
        self.assertAlmostEqual(energy,-29.5)
        self.assertEqual((single(a,b),single(c,d)),(-16.2,-16.2))

    def test_only_one_required(self):
        self.assertEqual(fold("GGGG","CCCC","AAAA","AAAA")[1:3],(4,0))
        self.assertEqual(fold("AAAA","AAAA","GGGG","CCCC")[1:3],(0,4))

    def test_wrong_partner_would_win(self):
        a,b,c,d = "GGGGGGGG","CCAAAAAA","AAAAAAAA","CCCCCCCC"
        e,i,j,_ = fold(a,b,c,d)
        self.assertGreater(e,RNA.duplexfold(a+"NNN"+c,d+"NNN"+b).energy)
        self.assertEqual((i,j),(2,0))

    def test_no_allowed_pair(self):
        with self.assertRaises(ValueError):
            fold("GGGG","AAAA","AAAA","CCCC")
        with self.assertRaises(ValueError):
            single("AAAA","AAAA")

    def test_reject_cross_and_spacer(self):
        for i,j in [(0,0),(7,7),(4,8),(9,5)]:
            s = list("."*22)
            s[i],s[j+11]="(",")"
            with self.assertRaises(ValueError):
                contacts("".join(s),11,4,4)

    def test_dna_in_worker_threads(self):
        from concurrent.futures import ThreadPoolExecutor
        def compute(_):
            a,b = "AGGTCGATGCCA", "TGGCATCGACCT"
            return (RNA.param().param_file, RNA.md().temperature,
                    RNA.duplexfold(a,b).energy, fold(a,b,a,b)[0])
        with ThreadPoolExecutor(max_workers=4) as pool:
            values = list(pool.map(compute,range(12)))
        self.assertEqual(len(set(values)),1)
        self.assertEqual(values[0][:3],("DNA - Mathews 2004",37.0,-16.2))

    def test_terminal_context(self):
        from diid import calculate_construct_energy
        a,b,c,d="GGGG","CCCC","AAAA","TTTT"
        _,v=calculate_construct_energy("test",(a,b,c,d,a+"NNN"+c,d+"NNN"+b))
        self.assertEqual(v[-2:],(fold(a,b,"AAAA","AAAA")[0],fold("AAAA","AAAA",c,d)[0]))
        self.assertLessEqual(v[2],min(v[-2:]))

    def test_step_count(self):
        from pipeline import grid,count_reference,read,ENGINE
        for steps in [(50,50,50),(11,19,17),(25,25,25),(50,1,7)]:
            spec=grid(read(ENGINE/"src/settings.json"),steps)
            h,u,v=steps
            expected=sum(len(range(k+50,min(1941,k+551),v)) for c in range(50,840,h)
                         for k in range(c+1051,1891,u))
            self.assertEqual(count_reference(1990,spec),expected)
        with self.assertRaises(ValueError):
            grid(read(ENGINE/"src/settings.json"),(10,0,10))
