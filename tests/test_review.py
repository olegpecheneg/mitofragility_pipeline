import sys
import tempfile
import unittest
from pathlib import Path
from Bio import SeqIO
from pipeline import PREP
sys.path.insert(0,str(PREP))
from dataprep.mt_coding import annotate, orient, CDS, reference_ok
from dataprep.sequence_builder import translate_dna_to_protein
from dataprep.mt_builder import generate_csv
from dataprep.robust import score

class ReviewTests(unittest.TestCase):
    seq = SeqIO.read(PREP / "sequences/ref_seq/Homo_sapiens_assembly38.chrM.fasta", "fasta").seq

    def test_genetic_code(self):
        self.assertTrue(reference_ok(self.seq))
        self.assertEqual(translate_dna_to_protein("ATATGAAGAAGG"), "MW**")
        for gene,(lo,hi) in CDS.items():
            seq = self.seq[lo-1:hi]
            if gene == "MT-ND6":
                seq = seq.reverse_complement()
            (seq + "A" * (-len(seq)%3)).translate(table=2, cds=True)

    def test_overlap(self):
        result = annotate(self.seq,8563,"A","G")
        self.assertEqual(result["consequence"],"mixed")
        self.assertIn("P>P:synonymous",result["codon_changes"])
        self.assertIn("T>A:missense",result["codon_changes"])

    def test_reverse(self):
        self.assertEqual(orient(self.seq,14167,"T","C"), ("C","T"))
        self.assertIn("GAG>GAA:E>E:synonymous",annotate(self.seq,14167,"C","T")["codon_changes"])
        with self.assertRaises(ValueError):
            orient(self.seq,14167,"A","G")

    def test_exclude(self):
        self.assertEqual(annotate(self.seq,73,"A","G")["consequence"],"outside_CDS")
        self.assertEqual(annotate(self.seq,4262,"A","C")["consequence"],"partial_stop")
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp)/"source.csv"
            src.write_text("position,ref_allele,alt_allele\n8563,A,G\n73,A,G\n14167,C,T\n14167,T,C\n")
            out = Path(tmp)/"out"
            generate_csv(src,out,"Full",1,synonymous_only=True)
            self.assertEqual([p.stem for p in out.glob("*.fasta")],["test_individual_1_snv_2"])

    def test_weight(self):
        s,r = score([dict(ref_energy=a,alt_energy=b,channel_input_changed=i!=2)
                     for i,(a,b) in enumerate([(-50,-60),(-60,-50),(-8,-8)])])
        self.assertEqual([x["weighted_delta"] for x in r],[-550,550,0])
        self.assertEqual(s["max_abs_weighted_delta"],550)
        self.assertEqual(s["n_changed_inputs"],2)
