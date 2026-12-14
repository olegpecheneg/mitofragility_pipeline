# MitoFragility Pipeline

How does a single mitochondrial DNA substitution change predicted duplex energies for sequence windows selected under the DIID hypothesis?

DIID stands for *Direct–Inverted–Inverted–Direct*. In this arrangement, a pair of direct repeats flanks a pair of inverted repeats. Shamanskiy et al. proposed that these nested repeats can bring distant sites of mitochondrial DNA into contact during replication and contribute to deletion formation.

This pipeline compares the same candidate structure in two sequences, the human mitochondrial reference (REF) and a sequence carrying an alternative allele (ALT). Each candidate, called a construct, has four arm coordinates and six sequence windows. Matching constructs by their coordinates lets us isolate the predicted energy change associated with a variant.

## Scope and authorship

I developed the workflow for my bioengineering and bioinformatics thesis at Immanuel Kant Baltic Federal University. The study focused on synonymous mtDNA variants associated with phenotypes in UK Biobank.

I wrote the [data preparation and analysis code](DataPreparing), automated execution on a Linux cluster, and implemented construct matching, statistical analysis and interactive reports. I used the DIID hypothesis from Shamanskiy et al. and the [MitoFragilityScore](MitoFragilityScore) engine by Nathan Fiorellino for construct generation, ViennaRNA energy calculations and fragility scoring.

## Quick start with Docker

Use Linux x86-64 or WSL2 with Docker running. Clone recursively to retrieve both pinned submodules. If you already have this revision with the submodules checked out, start at the build step.

```bash
git clone --recurse-submodules https://github.com/olegpecheneg/mitofragility_pipeline.git
cd mitofragility_pipeline
bash scripts/build.sh
mkdir -p results
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD/results:/output" mitofragility:local
```

The default command analyzes the two upstream fixtures in the short test interval. Open `results/<run-id>/report/index.html` in a browser. Keep the report directory together so the charts can load the bundled Plotly library offline.

The [Dockerfile](Dockerfile) packages the orchestration code, scoring engine, analysis modules, reference and demo inputs. The Linux AMD64 base image is pinned by digest. Python 3.12 dependencies are pinned by version and wheel SHA-256 in [requirements.txt](DataPreparing/requirements.txt).

The [CI workflow](.github/workflows/test.yml) builds the image on pushes and pull requests. It runs unit tests during the build, then executes the image offline and checks sample IDs, paired values, report links and archive contents. It does not publish an image.

## Input data

For a single-variant experiment, supply one full-length FASTA per substitution. Each file must contain one uppercase record using A, C, G, T or N. The filename stem becomes the sample ID. Use letters, digits and underscores because the engine uses hyphens as ID separators.

Place the FASTA files for one experiment in `samples/`. Only files ending in `.fasta` directly inside this directory are selected. Run the entire reference interval with the following command.

```bash
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD/samples:/input:ro" -v "$PWD/results:/output" \
  mitofragility:local --input /input --output /output --region Full
```

| Region | Coordinates in the reference | Purpose |
| --- | --- | --- |
| `Short_Test` | 10–1,999 | Default smoke test |
| `Full` | 1–16,569 | Whole linear reference |

The upstream loader uses a one-based start and an exclusive end. Full is encoded as `[1, 16570)`. This interval covers the reference once. It does not add windows spanning the circular junction.

## Prepare alternative sequences from a table

Skip this step if you already have the FASTA files. For a CSV, use the columns `position,ref_allele,alt_allele` with one-based coordinates. Save the table as `tables/variants.csv` and choose a new output directory.

```bash
mkdir -p prepared
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD/tables:/tables:ro" -v "$PWD/prepared:/prepared" \
  --entrypoint python mitofragility:local /app/DataPreparing/run_pipeline.py \
  generate --csv /tables/variants.csv --region Full --output /prepared/samples
```

For the MitoPhewas workbook format, replace `--csv /tables/variants.csv` with `--excel /tables/associations.xlsx --fdr 0.05`. Select the threshold for your study. The workbook reader filters on the supplied FDR column and orients Allele1 and Allele2 against the bundled rCRS. It does not transform phenotype effect estimates. Explicit CSV input must already use reference-first order.

Optional filters include `--positions` and `--trait` for Excel, and `--interval chrM:1000-2000` or `--exclude-snps '1555A>G'` for either source. Use `--synonymous-only` for substitutions that preserve amino acids in every affected coding frame. The default retains other classes. See generation.csv for codons, genes and selection status. The short demo covers noncoding variants. To prepare the full panel run

```bash
python DataPreparing/run_pipeline.py generate --region Full --excel DataPreparing/raw_data/MitoPhewas_associations.xlsx --fdr 0.056 --synonymous-only --output syn_panel
```

This example produces 73 FASTAs from 160 distinct positions. It does not reconstruct the thesis control selection.

Inspect `prepared/samples/generation.csv` for generated and skipped variants. Mount `$PWD/prepared/samples` as `/input` in the scoring command above.

## Execution and data flow

1. **Preparation.** The wrapper creates a fresh directory, copies the selected inputs and records their SHA-256 hashes, reference and interval in a manifest.
2. **Scoring.** MitoFragilityScore builds reference and sample constructs, calculates the three energy channels and writes raw scores.
3. **Pairing.** [The reporter](DataPreparing/dataprep/report.py) matches affected constructs to the reference within each center using the construct ID suffix. Relative files can be sparse or reordered. Unmatched and duplicate IDs stop the run.
4. **Analysis.** [The export module](DataPreparing/dataprep/exports.py) writes paired observations, descriptive statistics, distribution plots and searchable scatter plots.
5. **Archiving.** A completed run produces a work directory and a matching `.tar.gz` containing reports, settings, execution logs and raw computational outputs.

## Two-sided effects

Open the construct report for paired energies, extreme values and an interactive rank audit. The glossary under `_cohort/guide.html` explains each column. Manhattan shows signed ALT − REF, available robust Z and ALT rank minus REF rank. Markers stay at their genomic positions. Size increases with frequency. Volcano plots instead show one mean per site against −log10 of the adjusted q-value.

For each matched pair let d = ALT − REF. The robust score is 0.67448975 × (d − median(d)) / MAD, where MAD is the median absolute deviation from the sample median. Only the two legacy tail counts use the [Iglewicz–Hoaglin heuristic](https://www.itl.nist.gov/div898/handbook/eda/section3/eda35h.htm) of 3.5. Ranking uses all available values. A zero energy change can still have a large Z.

If MAD vanishes, use the median of absolute residuals from other samples in the same channel, centered within each sample and pooled by construct. The scale_source field records local, peer or undefined. Empty Z fields preserve all raw effects and ranks. Peer estimates depend on cohort composition.

Ranks start at one for the lowest energy and average ties. For each measure the report includes both signed extremes and the largest magnitude. The bottom, top and largest absolute 1% means use ceil(n/100) entries. All tied boundary IDs are flagged. The unique-pair mean gives identical REF and ALT window inputs one vote per distinct input tuple. See [methods in Russian](ROBUST_RU.md).

## Reading the reports

The summary uses **ALT − REF** in kcal/mol. A negative value means lower predicted energy for ALT. All current difference distributions and outlier tables use this same convention. Older diff JSON and outlier TXT files used REF − ALT. Regenerate those files before comparing releases.

| Output under `report/` | Contents |
| --- | --- |
| `index.html`, `summary.csv` | Mean energy changes, ranges in CSV and links by sample |
| `_cohort/robust/index.html`, `summary.csv`, `summary.json`, `constructs.csv` | Both tails of energy changes, robust Z, rank shifts and all tied extremes |
| `<sample>/comparison.html` | All three energy channels on shared REF and ALT axes |
| `<sample>/*_comparison_interactive.html` | One scatter per channel. Select a point to inspect a construct, its arm positions, sequence windows and three energy pairs |
| `<sample>/*_master_data.json` | Paired measurements, variant positions, alleles and construct metadata |
| `<sample>/*_sequence_search.csv` | Six sequence windows and energies for each point |
| `<sample>/*_comparison.png`, `*.txt` | Static scatter plots, detailed records and outlier counts |
| `<sample>/<channel>/` | REF, ALT and difference distributions, interactive plots and statistics in JSON for at least ten pairs |

EnergyLeft compares windows 1 and 2, EnergyRight compares windows 3 and 4, and Energy uses the combined windows 5 and 6. The engine calculates the combined energy independently. Do not sum the two component energies.

The combined duplex uses W1+NNN+W3 against W2+NNN+W4. The antiparallel alignment precludes simultaneous W1–W2 and W3–W4 contacts. NNN supplies three positions per strand, with no genomic distance term. The original engine uses RNA parameters. Treat this output as a sequence score pending validation of strand order and DNA thermodynamics.

The robust CSV includes the signed weight-based score W = (ALT − REF) × (|ALT| + |REF|) / 2 in squared energy units and both factors. Its maxima are descriptive. Group BH adjustment tests paired shifts and does not calibrate these maxima.

Use the scatter filters to search by sequence, position or energy and download selected points as CSV or JSON. Statistical reports include paired Wilcoxon tests, distribution summaries and tail fits where the data support them. Overlapping constructs share sequence, so interpret these tests as exploratory.

## Cohort and cross-variant analysis

Every run builds the cohort report before archiving. Follow the cohort link in `report/index.html` to `report/_cohort/index.html`. The report also includes `statistics.csv` and `statistics.json`. The sample name `_cohort` is reserved.

Each channel has histograms, empirical cumulative distributions and descriptive statistics for REF, ALT and paired ALT − REF. Two weighting schemes answer different questions.

- **Construct pairs** pools every matched pair. Samples with many affected constructs contribute more observations.
- **Sample means** first averages REF and ALT within each sample. Each sample has equal weight. For one unique substitution per sample this gives a distribution of variant means.

The report includes the Anderson–Darling normality check and paired Wilcoxon test when applicable, plus generalized Pareto fits for sufficiently populated tails. Statistical tests across overlapping constructs are exploratory.

The pipeline automatically runs Manhattan, volcano, strip, gene boxplots and signed extreme rankings for panels with at least two samples, one substitution per sample, unique sites and at least three pairs per channel in each sample. The default paired test is Wilcoxon with FDR 0.05. The substitution heatmap requires at least three distinct sites with the same substitution type. The report explains omissions and keeps the descriptive distributions even when the panel is ineligible.

To rebuild the reports from an existing run without repeating the energy calculations, run `python DataPreparing/run_pipeline.py report results/RUN_ID` in the installed environment. This updates the work directory only. A normal pipeline run includes all generated reports in its archive.

## Cluster execution with SLURM and Singularity

I submitted jobs over SSH to an Ubuntu cluster managed by SLURM. Singularity ran the workload on compute nodes. The current workflow builds one Docker image on a build host and converts that image to a portable SIF file. Compute nodes only need Singularity or Apptainer and access to shared storage.

On the build host, export the image and convert it with Singularity.

```bash
docker save -o mitofragility.tar mitofragility:local
singularity build mitofragility.sif docker-archive:"$PWD/mitofragility.tar"
```

Transfer the SIF, the submission script and the samples to shared storage. On the login node, load the site's container runtime and submit from the project directory.

```bash
export MITO_SIF="$PWD/mitofragility.sif"
export MITO_INPUT="$PWD/samples"
sbatch scripts/orchestrate_pipeline.slurm --region Full
squeue -u "$USER"
```

The [submission script](scripts/orchestrate_pipeline.slurm) requests 32 CPUs, 128 GiB RAM and 24 hours for one job. Adjust the allocation and wall time to the cluster policy. The engine has its own worker settings. Reserving 32 CPUs does not automatically start 32 workers.

## Native verification

On x86-64 Linux with Python 3.12, the following route runs the same engine and reports without a container. The two renamed fixtures exercise identifiers containing underscores.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --only-binary=:all: --require-hashes -r DataPreparing/requirements.txt
python -m unittest discover -s tests
mkdir demo-input
cp MitoFragilityScore/Individuals/test_individual_1.fasta demo-input/patient_001.fasta
cp MitoFragilityScore/Individuals/test_individual_2.fasta demo-input/test_individual_7_snv_3.fasta
python pipeline.py --input demo-input --output demo-results
python tests/check_demo.py demo-results
```

## Performance and computational limits

Runtime, memory and disk usage depend on interval length, construct spacing and sample count. Full runs can produce large CSV files and interactive reports. For large panels, process batches separately and retain the master JSON files for later comparison. No performance benchmark is available.

## References

- Shamanskiy V. et al. [Secondary structure of the human mitochondrial genome affects formation of deletions](https://doi.org/10.1186/s12915-023-01606-1). BMC Biology, 2023.
- Yonova-Doing E. et al. [An atlas of mitochondrial DNA genotype–phenotype associations in the UK Biobank](https://doi.org/10.1038/s41588-021-00868-1). Nature Genetics, 2021.
- Nathan Fiorellino. [MitoFragilityScore source at the revision used here](https://github.com/NathanFiorellino/MitoFragilityScore/tree/71a490479c128a76aa8995224426c1d52d51e99d).
