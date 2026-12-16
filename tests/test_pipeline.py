from contextlib import chdir
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

from Bio import SeqIO
from pipeline import ENGINE, PREP, prepare, read, finish

sys.path.insert(0, str(PREP))
sys.path.insert(0, str(ENGINE / "src"))
import UtilitiesFunction as uf
from dataprep.report import rows
from dataprep.stats_utils import calculate_anderson


class PipelineTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.inputs = self.root / "inputs"
        self.inputs.mkdir()
        self.run = self.root / "run"

    def add(self, name):
        shutil.copy(ENGINE / "Individuals/test_individual_1.fasta", self.inputs / (name + ".fasta"))

    def test_upstream_preserves_python_sources(self):
        self.add("fixture")
        prepare(self.run, self.inputs, "Short_Test", mode="upstream")
        self.assertEqual(read(self.run / "manifest.json")["mode"], "upstream")
        self.assertFalse((self.run / "src/diid.py").exists())
        for path in (ENGINE / "src").glob("*.py"):
            self.assertEqual(path.read_bytes(), (self.run / "src" / path.name).read_bytes())

    def test_default_is_oriented_dna(self):
        self.add("fixture")
        prepare(self.run, self.inputs, "Short_Test")
        manifest = read(self.run / "manifest.json")
        self.assertEqual((manifest["mode"], manifest["parameters"]), ("diid", "DNA Mathews 2004"))
        self.assertTrue((self.run / "src/diid.py").exists())

    def test_group_only_contains_selected_files(self):
        self.add("patient_001")
        prepare(self.run, self.inputs, "Short_Test")
        self.assertEqual(read(self.run / "Individuals/group_file.json"), {"Samples": ["patient_001"]})
        self.assertFalse((self.run / "Individuals/test_individual_1.fasta").exists())

    def test_full_with_upstream_loader(self):
        self.add("test_individual_7_snv_3")
        prepare(self.run, self.inputs, "Full")
        with chdir(self.run / "src"):
            seq, _, coords = uf.load_reference_sequence("g38_Mt", "Full")
            expected = SeqIO.read(next(Path("../Sequences/Reference").glob("*.fasta")), "fasta")
            self.assertEqual(seq, str(expected.seq).upper())
            self.assertEqual(len(seq), 16569)
            self.assertEqual(coords, [1])

    def test_reuse_denied(self):
        self.add("sample")
        prepare(self.run, self.inputs, "Short_Test")
        with self.assertRaises(FileExistsError):
            prepare(self.run, self.inputs, "Short_Test")

    def test_empty_input(self):
        with self.assertRaises(ValueError):
            prepare(self.run, self.inputs, "Short_Test")

    def test_invalid_id(self):
        self.add("bad-id")
        with self.assertRaises(ValueError):
            prepare(self.run, self.inputs, "Short_Test")

    def test_no_false_success(self):
        import subprocess
        self.add("a")
        prepare(self.run, self.inputs, "Short_Test")
        with self.assertRaises(subprocess.CalledProcessError):
            finish(self.run)
        self.assertFalse(self.run.with_suffix(".tar.gz").exists())

    def test_duplicate_key(self):
        path = self.root / "duplicate.csv"
        path.write_text("ConstructID\nref-CGS-1\nref-CGS-1\n")
        with self.assertRaises(ValueError):
            rows(path, "ref")

    def test_upstream_id(self):
        name = "test_individual_7_snv_3"
        ref = uf.form_reference_sequence_ID("g38_Mt", "Short_Test")
        self.assertEqual(uf.form_relative_sequence_ID(ref, name), "SEQ-g38_Mt-Short_Test-" + name)

    def test_large_sample(self):
        import math
        self.assertTrue(math.isnan(calculate_anderson(range(5001))[0]))

    def test_sparse_reordered_rows(self):
        from dataprep.report import compare
        ref = "SEQ-g38_Mt-Full"
        alt = ref + "-patient_001"

        def put(path, text):
            path = self.run / path
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)

        put("Sequences/reference_sequence_information.json", '{"g38_Mt":{"Path":"ref.fa"}}')
        put("Sequences/ref.fa", ">ref\nAACCGGTT\n")
        header = "ConstructID,EnergyLeft,EnergyRight,Energy\n"
        put(f"Energies/{ref}/{ref}-CGS-A-EF.csv", header +
            f"{ref}-CGS-A-CON-1,10,20,30\n{ref}-CGS-A-CON-2,40,50,60\n")
        put(f"Energies/{alt}/{alt}-CGS-A-EF.csv", header + f"{alt}-CGS-A-CON-2,41,51,61\n")
        put(f"Constructs/{alt}/{alt}-CGS-A-CF.csv",
            "ConstructID,CenterPosition,Arm1Start,Arm2Start,Arm3Start,Arm4Start,"
            "SequenceWindow1,SequenceWindow2,SequenceWindow3,SequenceWindow4,SequenceWindow5,SequenceWindow6\n"
            f"{alt}-CGS-A-CON-2,2,1,3,5,7,AA,CC,GG,TT,A,C\n")
        put(f"Fragility/{alt}/{alt}-CGS-A-FF.csv", "ContainsVariant\nFalse\nTrue\n")
        put("Sequences/Relative/patient_001.csv", "1,S,C\n")
        points = list(compare(self.run, ref, "patient_001"))
        self.assertEqual([(p["ref_energy"], p["alt_energy"]) for p in points],
                         [(40, 41), (50, 51), (60, 61)])

    def test_group_rejects_duplicate_sites(self):
        import subprocess
        import json
        for name in ("first", "other"):
            (self.root / f"{name}_master_data.json").write_text(json.dumps([{"snp": 100}]))
        result = subprocess.run([sys.executable, str(PREP / "dataprep/run_all_analysis.py"),
                                 str(self.root), "--no-png"], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Duplicate position", result.stderr)

    def test_cohort_weighting_and_direction(self):
        from dataprep.aggregate_plots import levels
        import numpy as np
        pairs, means = levels([np.array([[1., 5.]]), np.array([[3., 1.], [7., 5.]])])
        self.assertAlmostEqual((pairs[:, 1] - pairs[:, 0]).mean(), 0)
        self.assertAlmostEqual((means[:, 1] - means[:, 0]).mean(), 1)

    def test_single_sample_keeps_distributions(self):
        from dataprep.aggregate_plots import aggregate, CHANNELS
        import json
        root = self.root / "report"
        (root / "sample").mkdir(parents=True)
        points = [dict(energy_type=c, ref_energy=3, alt_energy=2, snp=45,
                       variant_count=1, alt_allele="A") for c in CHANNELS]
        (root / "sample/sample_master_data.json").write_text(json.dumps(points))
        aggregate(root, ["sample"])
        cohort = root / "_cohort"
        self.assertIn("at least two samples", (cohort / "index.html").read_text())
        rows = json.loads((cohort / "statistics.json").read_text())
        self.assertEqual(len(rows), 18)
        self.assertEqual(rows[2]["mean"], -1)
        self.assertFalse((cohort / "group").exists())


class RobustTests(unittest.TestCase):
    @staticmethod
    def records(d, ref=None):
        ref = ref if ref is not None else [0] * len(d)
        return [dict(ref_energy=x, alt_energy=x+y, individual_id="s", energy_type="Energy")
                for x, y in zip(ref, d, strict=True)]

    def test_ref_alt_swap(self):
        from dataprep.robust import score
        records = self.records([-8, -1, 0, 1, 10], [3, 5, 6, 1, 4])
        a, pa = score(records)
        b, pb = score([dict(r, ref_energy=r["alt_energy"], alt_energy=r["ref_energy"]) for r in records])
        for name in ("delta", "robust_z", "rank_change"):
            self.assertEqual(a["min_"+name], -b["max_"+name])
            self.assertEqual(a["max_abs_"+name], b["max_abs_"+name])
            self.assertEqual(a[f"top_abs_1_percent_{name}_mean"], b[f"top_abs_1_percent_{name}_mean"])
            for p, q in zip(pa, pb):
                self.assertEqual(p[name], -q[name])
        for edge in ("best", "worst"):
            self.assertEqual(a[edge+"_alt_rank_change"], -b[edge+"_ref_rank_change"])

    def test_zero_mad_rare_event(self):
        from dataprep.robust import score
        for sign in (-1, 1):
            s, rows = score(self.records([0]*99+[sign*9]))
            self.assertIsNone(s["max_abs_robust_z"])
            self.assertEqual(s["max_abs_delta"], 9)
            self.assertTrue(rows[-1]["is_max_abs_delta"])
            self.assertEqual(s["max_abs_rank_change"], 49.5)

    def test_uniform_shift(self):
        from dataprep.robust import score
        s, _ = score(self.records([4]*10))
        self.assertEqual(s["mean_delta"], 4)
        self.assertEqual(s["max_abs_rank_change"], 0)
        self.assertIsNone(s["min_robust_z"])

    def test_cutoff_and_ties(self):
        from dataprep.robust import score
        s, rows = score(self.records([0]*98+[-4, 4, 5]))
        self.assertEqual(s["k"], 2)
        self.assertEqual(s["top_abs_1_percent_delta_mean"], 4.5)
        self.assertEqual(s["bottom_1_percent_delta_mean"], -2)
        self.assertEqual(sum(r["top_abs_1_percent_delta"] for r in rows), 3)

    def test_both_z_tails(self):
        from dataprep.robust import score
        s, rows = score(self.records([-10,-1,0,1,10]))
        self.assertAlmostEqual(s["max_robust_z"], 6.7448975)
        self.assertEqual((s["n_z_negative"], s["n_z_positive"]), (1,1))
        self.assertEqual(s["scale_source"], "local")

    def test_midrank_endpoints(self):
        from dataprep.robust import score
        s, rows = score(self.records([2,-1,-2], [0,1,2]))
        self.assertEqual(rows[1]["alt_rank"], 1.5)
        self.assertEqual(s["best_alt_rank_change"], -1)
        self.assertEqual(s["worst_alt_rank_change"], 2)
        self.assertEqual(sum(r["rank_change"] for r in rows), 0)

    def test_peer_centering_exclusion_and_channel(self):
        import json
        from dataprep.robust import analyze
        with tempfile.TemporaryDirectory() as root:
            a,b = [Path(root)/name for name in ("a","b")]
            a.write_text(json.dumps(self.records([0]*20+[10])))
            b.write_text(json.dumps([dict(r, individual_id="b") for r in self.records([98,100,102])] +
                                    [dict(r, energy_type="EnergyLeft") for r in self.records([0]*10)]))
            s, _ = next(analyze([a,b], "Energy"))
            self.assertEqual(s["scale_source"], "peer")
            self.assertAlmostEqual(s["max_robust_z"], 3.37244875)
            b.write_text(json.dumps(self.records([42]*3)))
            self.assertEqual(next(analyze([a,b], "Energy"))[0]["scale_source"], "undefined")

    def test_equal_input_weight(self):
        from dataprep.robust import score
        records = self.records([0,0,0,4])
        for r, group in zip(records, "aaab"):
            r["window_pair"] = group
        s,_ = score(records)
        self.assertEqual((s["unique_pairs"], s["mean_delta"], s["unique_mean_delta"]), (2,1,2))

    def test_arithmetic_noise(self):
        from dataprep.robust import score
        self.assertEqual(score(self.records([.1]*3, [.2, 1, 2]))[0]["mad"], 0)

    def test_invalid_pairs(self):
        from dataprep.robust import score
        for d in ([], [float("inf")], [float("nan")]):
            with self.assertRaises(ValueError):
                score(self.records(d))


class ReportTests(unittest.TestCase):
    def test_tied_cdf(self):
        import numpy as np
        from dataprep.stats_utils import calculate_survival_and_cdf
        result = calculate_survival_and_cdf(np.array([0]*8+[1]*2))
        self.assertEqual(result["cdf"], [.8]*8+[1]*2)

    def test_consistent_sign(self):
        import numpy as np
        from dataprep.stats import calculate_outlier_stats
        from dataprep.stats_utils import calculate_wilcoxon_test
        ref = np.arange(12, dtype=float)
        self.assertEqual(calculate_outlier_stats(ref,ref-3)[0],-3)
        w = calculate_wilcoxon_test(ref,ref-3)
        self.assertEqual(w["mean_difference"], -3)
        self.assertIn("ref > alt",w["ref_vs_alt"])

    def test_no_empty_tail_panels(self):
        import numpy as np
        from dataprep.plots import create_interactive_analysis_plot
        fig = create_interactive_analysis_plot("EnergyLeft","diff",np.array([-2]*33+[0]*3),"example")
        self.assertEqual(len(fig.layout.annotations),4)
        self.assertEqual(list(fig.data[0].y),[33,3])

    def test_two_large_samples(self):
        import numpy as np
        from dataprep.aggregate_plots import levels
        from dataprep.robust import score
        x = np.arange(10000,dtype=float)
        pairs, means = levels([np.column_stack((x,x+1)),np.column_stack((x,x-1))])
        self.assertEqual((len(pairs),len(means)),(20000,2))
        s,rows = score(RobustTests.records([0]*9999+[-9]))
        self.assertEqual(s["k"],100)
        self.assertAlmostEqual(s["top_abs_1_percent_delta_mean"],.09)
        self.assertEqual(len(rows),10000)

    def test_gpd_panels_when_supported(self):
        import numpy as np
        from dataprep.plots import create_interactive_analysis_plot
        x = np.random.default_rng(42).normal(size=10000)
        fig = create_interactive_analysis_plot("Energy","diff",x,"example")
        self.assertEqual(len(fig.layout.annotations),8)

    def test_strongest_z_two_unchanged_pairs(self):
        from dataprep.robust import score, sample_block
        delta = [-4.3]*10+[-3.8]+[-3.6]*4+[-3.4]*6+[-3.3,-3]+[-2.9]*7+[-2.8,-2.5,-1.5,-1,0,0]
        s,rows = score(RobustTests.records(delta))
        self.assertAlmostEqual(s["max_abs_robust_z"],4.5865303013)
        self.assertEqual([r["delta"] for r in rows if r["is_max_abs_robust_z"]],[0,0])
        html,_ = sample_block(s,rows,0)
        self.assertIn("Показать 2 из 36",html)
        self.assertIn("max |ΔR|",html)

    def test_both_signs_share_extreme(self):
        from dataprep.robust import score, sample_block
        s,rows = score(RobustTests.records([-9,-1,0,1,9]))
        html,_ = sample_block(s,rows,0)
        self.assertIn("selectRows(0,3,9.0,1)",html)
        self.assertEqual(sum(r["is_max_abs_robust_z"] for r in rows),2)
