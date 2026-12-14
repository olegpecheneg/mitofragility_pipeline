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
            if not href.startswith("https://") and href.endswith((".html", ".js", ".csv", ".png")):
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
    assert isclose(float(row["mean_alt_minus_ref"]), diff["distribution_stats"]["mean"], abs_tol=1e-10)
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

robust = cohort / "robust"
summary = json.loads((robust / "summary.json").read_text())
assert len(summary) == 6
with (robust / "constructs.csv").open() as stream:
    details = list(csv.DictReader(stream))
assert len(details) == 216
for s in summary:
    channel = s["energy_type"]
    points = [p for p in details if p["individual_id"] == s["individual_id"] and p["energy_type"] == channel]
    assert len(points) == s["n"] == 36 and s["k"] == 1
    assert s["unique_pairs"] == {"Energy":36, "EnergyLeft":6, "EnergyRight":35}[channel]
    assert sum(float(p["rank_change"]) for p in points) == 0
    assert all(isclose(float(p["delta"]), float(p["alt_energy"])-float(p["ref_energy"]), abs_tol=1e-10)
               for p in points)
    assert s["max_abs_delta"] == max(abs(float(p["delta"])) for p in points)
    if channel == "EnergyRight":
        assert s["scale_source"] == "undefined" and s["n_equal"] == 33
        assert all(not p["robust_z"] for p in points)
    elif channel == "EnergyLeft" and s["snp"] == 1231:
        assert isclose(s["max_robust_z"], 13.489795, rel_tol=1e-6)
        assert all(float(p["delta"]) == 0 for p in points if p["is_max_robust_z"] == "True")
    else:
        assert s["scale_source"] == "local"
    with (cohort / "group/manhattan_extreme" / channel / f"{channel}_data.csv").open() as stream:
        assert [p for p in csv.DictReader(stream) if p["individual_id"] == s["individual_id"]] == points
print("Validated signs, ties, ranks, repeated windows, zero MAD and Manhattan data.")

guide = (cohort / "guide.html").read_text()
for path in report.rglob("*.csv"):
    with path.open(encoding="utf-8-sig") as file:
        missing = [k for k in next(csv.reader(file)) if k not in guide]
    assert not missing, (path,missing)
example, = [r for r in details if r["individual_id"] == "patient_001" and r["energy_type"]=="Energy"
            and r["construct_id"].endswith("CEN-100-CON-1151-1201")]
assert [float(example[k]) for k in ("ref_energy","alt_energy","ref_rank","alt_rank","rank_change")] == [-35,-35,30,35.5,5.5]
assert "alt - ref" in (report/"patient_001/patient_001_outliers_statistics.txt").read_text()
print("Validated glossary coverage for all CSV columns and 30 to 35.5 midrank example.")
