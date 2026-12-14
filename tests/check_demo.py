"""Validate the shipped two-fixture example after the image has run."""
import csv
import json
from math import isclose
from pathlib import Path
import re
import sys
import tarfile

base = Path(sys.argv[1])
archive, = base.glob("*.tar.gz")
report = archive.parent / archive.name.removesuffix(".tar.gz") / "report"
counts = json.loads((report / "summary.json").read_text())
assert counts == {"patient_001": 36, "test_individual_7_snv_3": 36}, counts
with tarfile.open(archive) as tar:
    names = set(tar.getnames())
    assert "report/index.html" in names
    for page in report.rglob("*.html"):
        assert str(page.relative_to(report.parent)) in names
        for href in re.findall(r'(?:href|src)="([^"]+)"', page.read_text()):
            if href.endswith((".html", ".js", ".csv", ".png")):
                assert (page.parent / href).is_file(), (page, href)
with (report / "summary.csv").open() as stream:
    rows = list(csv.DictReader(stream))
assert len(rows) == 6
for row in rows:
    sample, energy = row["sample"], row["energy"]
    folder = report / sample
    master = json.loads((folder / f"{sample}_master_data.json").read_text())
    points = [p for p in master if p["energy_type"] == energy]
    assert len({p["construct_id"] for p in points}) == 36
    assert all(p["individual_id"] == sample and p["snp"] for p in points)
    assert (folder / f"{energy}_comparison_interactive.html").is_file()
    assert (folder / f"{energy}_sequence_search.csv").is_file()
    assert (folder / f"{energy}_detailed_data.txt").is_file()
    diff = json.loads((folder / energy / f"{sample}_{energy}_diff_full_results.json").read_text())
    assert isclose(float(row["mean_alt_minus_ref"]), -diff["distribution_stats"]["mean"], abs_tol=1e-10)
print("Validated both samples, 216 energy pairs, distributions, local links and archive.")

cohort = report / "_cohort"
assert "_cohort/index.html" in (report / "index.html").read_text()
stats = json.loads((cohort / "statistics.json").read_text())
assert len(stats) == 18
for row in stats:
    assert row["n"] == (72 if row["level"] == "Construct pairs" else 2)
    if row["series"] == "ALT − REF":
        means = [float(r["mean_alt_minus_ref"]) for r in rows if r["energy"] == row["channel"]]
        assert isclose(row["mean"], sum(means)/len(means), abs_tol=1e-10)
for suffix in ("manhattan", "volcano_plot", "strip_plot", "boxplot_by_gene"):
    assert len(list(cohort.rglob(f"*_{suffix}.html"))) == 3, suffix
assert list(cohort.rglob("bar_plot_*.html"))
assert "Heatmap omitted" in (cohort / "index.html").read_text()
print("Validated pooled and sample-weighted reports, group plots and heatmap eligibility.")
