# MitoFragility Pipeline Execution Guide

Complete step-by-step explanation of how the automated mitochondrial fragility score pipeline works, from submission to final results.

---

## 📋 Table of Contents

1. [Overview](#overview)
2. [Pre-Execution Checklist](#pre-execution-checklist)
3. [Pipeline Submission](#pipeline-submission)
4. [Orchestrator (Master Job)](#orchestrator-master-job)
5. [Step 1: SNV Generation](#step-1-snv-generation)
6. [Step 2: Prepare MitoFragilityScore Input](#step-2-prepare-mitofragililityscore-input)
7. [Step 3: Docker Analysis](#step-3-docker-analysis)
8. [Step 4: Visualization & Archive](#step-4-visualization--archive)
9. [Monitoring Execution](#monitoring-execution)
10. [Output Interpretation](#output-interpretation)

---

## Overview

The MitoFragility pipeline is a **4-stage SLURM-based automated system** that combines:
- **DataPreparing** (SNV generation and statistical analysis)
- **MitoFragilityScore** (Docker-based fragility scoring)

### Pipeline Flow

```
START
  ↓
[Orchestrator Job Submitted] 
  ├── Validates environment
  ├── Checks input files
  ├── Submits Stage 1 → Stage 2 → Stage 3 → Stage 4
  └── Tracks job IDs
  ↓
[STAGE 1: SNV Generation]
  Reads FASTA → Generates SNV CSV files → Logs results
  ↓ (depends on Stage 1)
[STAGE 2: Prepare Input]
  Copies FASTA/CSV → Updates JSON configs → Validates structure
  ↓ (depends on Stage 2)
[STAGE 3: Docker Analysis]
  Builds image → Runs container → Calculates fragility scores
  ↓ (depends on Stage 3)
[STAGE 4: Visualization & Archive]
  Generates HTML reports → Creates tar.gz archive → Generates summary
  ↓
RESULTS in results/ directory
END
```

### Total Execution Time
- **Estimated**: ~21 hours
  - Step 1: 6 hours
  - Step 2: 1 hour
  - Step 3: 12 hours (Docker analysis)
  - Step 4: 2 hours

### Resource Allocation
- **Total CPU cores**: 34 (8 + 4 + 18 + 4)
- **Total RAM**: 160 GB (32 + 16 + 96 + 16)

---

## Pre-Execution Checklist

Before submitting the pipeline, ensure:

### ✅ Repository Setup
```bash
# Verify you're in the root directory
cd /path/to/MitoFragility

# Ensure submodules are initialized
git submodule init
git submodule update --recursive

# Verify file structure
ls -la DataPreparing/  # Should exist
ls -la MitoFragilityScore/  # Should exist
ls -la scripts/orchestrate_pipeline.slurm  # Should exist
```

### ✅ Input Data
```bash
# Verify FASTA files exist
ls DataPreparing/fastas/*.fasta

# Example FASTA file structure:
# >individual_1_sequence_1
# ATCGATCGATCGATCG...
# >individual_1_sequence_2
# GATCGATCGATCGAT...
```

### ✅ Python Environment
```bash
# Verify Python 3.8+ is available
python3 --version

# Verify pip works
pip --version
```

### ✅ Docker Setup (for Step 3)
```bash
# Verify Docker is installed and running
docker --version
docker ps  # Should return (even if empty)

# Verify MitoFragilityScore Dockerfile exists
ls MitoFragilityScore/Dockerfile
```

### ✅ SLURM System
```bash
# Verify SLURM is available
sbatch --version
squeue  # List current jobs
```

### ✅ Disk Space
```bash
# Check available space (need ~500GB)
df -h

# The pipeline will create:
# - DataPreparing/output/  (SNV files)
# - DataPreparing/logs/    (analysis logs)
# - MitoFragilityScore/Fragility/  (results)
# - MitoFragilityScore/Energies/   (energy calculations)
# - results/analysis_YYYYMMDD_HHMMSS.tar.gz  (final archive)
```

---

## Pipeline Submission

### How to Submit

```bash
cd /path/to/MitoFragility

# Submit the orchestrator job
sbatch scripts/orchestrate_pipeline.slurm
```

### What Happens Immediately

1. **SLURM receives the orchestrator job**
   - Job name: `mito_pipeline_orchestrator`
   - Resource allocation: 1 CPU, 4GB RAM, 30 minutes
   - Logs: `logs/orchestrator_<JOBID>.log`

2. **Orchestrator starts running**
   - Takes ~2-5 minutes to complete
   - Validates environment
   - Submits 4 child jobs
   - Exits (the child jobs continue independently)

3. **You get back to your terminal**
   - Job submission is asynchronous
   - Child jobs continue running on the cluster

### Monitoring Submission

```bash
# Check if orchestrator completed (should be COMPLETED)
squeue -j <ORCHESTRATOR_JOBID>

# View orchestrator output
tail -f logs/orchestrator_<JOBID>.log
```

---

## Orchestrator (Master Job)

### Script: `scripts/orchestrate_pipeline.slurm`

### What It Does

#### Phase 1: Initialization
```
1. Determines directory paths
   - SCRIPT_DIR = where the script is (scripts/)
   - REPO_ROOT = parent directory (MitoFragility/)
   - LOGS_DIR = logs/ subdirectory

2. Creates logs directory
   - mkdir -p logs/
   - This directory will hold all job logs

3. Displays start information
   - Timestamp: $(date)
   - Job ID: $SLURM_JOB_ID
   - Repository path: $REPO_ROOT
```

#### Phase 2: Environment Validation
```
Checks required files exist:
✓ scripts/step1_dataprep_snv_generation.slurm
✓ scripts/step2_prepare_mitofrags_input.slurm
✓ scripts/step3_run_mitofrags_docker.slurm
✓ scripts/step4_visualize_and_archive.slurm
✓ DataPreparing/run_pipeline.py
✓ MitoFragilityScore/Dockerfile

Checks for input data:
✓ Counts FASTA files in DataPreparing/fastas/
✓ Warns if no FASTA files found

Checks for required tools:
✓ Docker installed and available
✓ Python 3 installed and available
```

#### Phase 3: Job Submission
```
Submits 4 SLURM jobs in sequence with dependencies:

1. SUBMIT STEP 1 (independent job)
   sbatch scripts/step1_dataprep_snv_generation.slurm
   → Returns: STEP1_JOBID (e.g., 12345)
   
2. SUBMIT STEP 2 (depends on Step 1 completing successfully)
   sbatch --dependency=afterok:12345 scripts/step2_prepare_mitofrags_input.slurm
   → Returns: STEP2_JOBID (e.g., 12346)
   → Will not start until job 12345 completes with EXIT_CODE=0
   
3. SUBMIT STEP 3 (depends on Step 2)
   sbatch --dependency=afterok:12346 scripts/step3_run_mitofrags_docker.slurm
   → Returns: STEP3_JOBID (e.g., 12347)
   → Will not start until job 12346 completes successfully
   
4. SUBMIT STEP 4 (depends on Step 3)
   sbatch --dependency=afterok:12347 scripts/step4_visualize_and_archive.slurm
   → Returns: STEP4_JOBID (e.g., 12348)
   → Will not start until job 12347 completes successfully
```

#### Phase 4: Tracking & Status Report
```
Creates a tracking file: logs/job_tracking_<ORCHESTRATOR_JOBID>.txt

Contents:
─────────────────────────────────────────────
MitoFragility Pipeline Orchestration - Job Tracking
Started: [timestamp]
Orchestrator Job ID: [ORCHESTRATOR_ID]

Submitted Jobs (Execution Order):
  1. Step 1: 12345 - DataPreparing SNV Generation
  2. Step 2: 12346 - Prepare MitoFragilityScore Input
  3. Step 3: 12347 - Run MitoFragilityScore Docker
  4. Step 4: 12348 - Visualization and Archiving

Total Expected Duration: ~21 hours
─────────────────────────────────────────────

This file helps you track the job chain.
```

#### Phase 5: Exit
```
Orchestrator completes and exits.
The 4 child jobs continue running independently on the cluster.

Status: COMPLETED (successfully submitted all jobs)
```

### Key Points About Orchestrator

- **Duration**: 2-5 minutes (just for validation and submission)
- **Resources**: Minimal (1 CPU, 4GB RAM)
- **Exit Strategy**: Exits after submitting child jobs
- **If child job fails**: Dependent jobs won't start (dependency fails)
- **Logs**: See `logs/orchestrator_*.log` for submission status

---

## Step 1: SNV Generation

### Script: `scripts/step1_dataprep_snv_generation.slurm`

### Purpose
Generate SNV (Single Nucleotide Variant) CSV files from input FASTA sequences. This is the first computational stage that produces data for downstream analysis.

### Resource Allocation
- **CPU**: 8 cores
- **RAM**: 32 GB
- **Time limit**: 6 hours
- **Job name**: `mito_step1`
- **Logs**: `logs/step1_*.log`, `logs/errors_step1_*.log`

### What Happens Step-by-Step

#### Phase 1: Environment Setup (Minutes 0-1)
```bash
# 1. Log job information
echo "STEP 1: DataPreparing - SNV Generation"
echo "Job ID: 12345"
echo "Start time: 2026-06-15 10:30:45"

# 2. Determine directory paths
REPO_ROOT = /path/to/MitoFragility
DATAPREP_DIR = /path/to/MitoFragility/DataPreparing
LOGS_DIR = /path/to/MitoFragility/logs
```

#### Phase 2: Verification (Minutes 1-2)
```bash
# 1. Check directories exist
✓ Verify DATAPREP_DIR exists
✓ Verify LOGS_DIR exists

# 2. Check Python availability
which python3
→ /usr/bin/python3
python3 --version
→ Python 3.8.10

# 3. Locate input FASTA files
ls DataPreparing/fastas/*.fasta
→ found 3 FASTA files:
   - individual_1.fasta
   - individual_2.fasta
   - individual_3.fasta

# 4. Count total sequences
find DataPreparing/fastas -name "*.fasta" | wc -l
→ 3 files
```

#### Phase 3: Python Environment Setup (Minutes 2-5)
```bash
# 1. Create Python virtual environment (if needed)
python3 -m venv DataPreparing/.venv
→ Creates isolated Python environment
   Location: DataPreparing/.venv/

# 2. Activate virtual environment
source DataPreparing/.venv/bin/activate
→ Changes $PATH so python/pip refer to .venv versions
→ Isolates project dependencies from system Python

# 3. Upgrade pip
pip install --quiet --upgrade pip
→ Ensures latest pip for package installation

# 4. Install requirements
pip install --quiet -r DataPreparing/requirements.txt
→ Installs all dependencies:
   - numpy (numerical computing)
   - pandas (data handling)
   - matplotlib (plotting)
   - plotly (interactive visualizations)
   - biopython (DNA sequence handling)
   - mplcursors (interactive plot features)
   - mpld3 (D3 visualization integration)
```

#### Phase 4: Data Processing (Minutes 5-350)
```bash
# 1. Change to DataPreparing directory
cd DataPreparing

# 2. Run the main analysis pipeline
python run_pipeline.py \
    --input fastas/ \
    --output output/ \
    --log logs/ \
    --config config.json

# What happens inside run_pipeline.py:

## A. Data Loading
for each file in fastas/:
    Load FASTA file
    Parse sequences:
        - individual ID: individual_1
        - sequence ID: seq_001
        - nucleotide sequence: ATCGATCGATCG...

## B. SNV Detection & Analysis
for each sequence:
    Compare against reference mitochondrial genome
    Identify Single Nucleotide Variants (SNVs):
        - Position in sequence
        - Original nucleotide (reference)
        - Variant nucleotide (alternate)
        - Frequency in population
        - Annotation (coding/non-coding)
    
    Run statistical analysis:
        - Energy prediction (ViennaRNA)
        - Structural stability assessment
        - Mutation impact scoring

## C. Output Generation
for each SNV set:
    Write CSV file:
        output/individual_1_snvs.csv
        - Columns: position, ref, alt, frequency, energy_delta
    
    Write analysis report:
        output/individual_1_analysis.json
        - Summary statistics
        - Quality metrics
        - Variant calls

## D. Logging
Log every operation:
    logs/step1_analysis.log
    2026-06-15 10:35:22 | Processing individual_1.fasta
    2026-06-15 10:35:45 | Found 127 SNVs in individual_1
    2026-06-15 10:36:10 | Energy calculation complete
    2026-06-15 10:40:15 | Wrote output/individual_1_snvs.csv
```

#### Phase 5: Verification & Completion (Minutes 350-360)
```bash
# 1. Verify output files were created
ls -la output/*.csv
→ individual_1_snvs.csv (1.2 MB)
→ individual_2_snvs.csv (1.5 MB)
→ individual_3_snvs.csv (0.8 MB)

# 2. Check output integrity
wc -l output/*.csv
→ Each CSV has headers + SNV rows

# 3. Verify no errors occurred
echo "Analysis complete"
echo "Generated 3 SNV files"
echo "Total SNVs: 392"

# 4. Job completion
exit 0  # Successful completion
```

### Output Files Created

**Location**: `DataPreparing/output/`

```
output/
├── individual_1_snvs.csv
│   └── Columns: position, ref_allele, alt_allele, frequency, energy_score, ...
├── individual_2_snvs.csv
├── individual_3_snvs.csv
├── individual_1_analysis.json
├── individual_2_analysis.json
├── individual_3_analysis.json
├── summary_statistics.json
└── analysis_log.txt
```

### If Step 1 Fails

**Symptoms**: 
- Job status shows `FAILED` or `CANCELLED`
- `logs/errors_step1_*.log` contains error messages

**Common Issues**:
```bash
# Issue: FASTA files not found
Error: No FASTA files in DataPreparing/fastas/
Solution: Add FASTA files to that directory

# Issue: Python dependencies missing
Error: ModuleNotFoundError: No module named 'numpy'
Solution: requirements.txt not installed. Check Step 3 dependency installation

# Issue: Out of memory
Error: MemoryError during analysis
Solution: Increase --mem in SLURM script (was 32G, try 48G)

# Issue: Time limit exceeded
Error: TIMEOUT - step exceeded 06:00:00
Solution: Increase --time in SLURM script
```

---

## Step 2: Prepare MitoFragilityScore Input

### Script: `scripts/step2_prepare_mitofrags_input.slurm`

### Purpose
Transform SNV data and FASTA files into the specific format required by MitoFragilityScore Docker container. Acts as a data bridge between two independent tools.

### Resource Allocation
- **CPU**: 4 cores
- **RAM**: 16 GB
- **Time limit**: 1 hour
- **Job name**: `mito_step2_prepare`
- **Logs**: `logs/step2_*.log`
- **Dependency**: Only starts after Step 1 completes successfully

### What Happens Step-by-Step

#### Phase 1: Initialization (Minutes 0-1)
```bash
# 1. Log start information
echo "STEP 2: Prepare MitoFragilityScore Input"
echo "Job ID: 12346"
echo "Depends on: Job 12345 (Step 1)"

# 2. Determine paths
REPO_ROOT = /path/to/MitoFragility
DATAPREP_DIR = /path/to/MitoFragility/DataPreparing
MITO_DIR = /path/to/MitoFragility/MitoFragilityScore
```

#### Phase 2: Verification (Minutes 1-2)
```bash
# 1. Verify Step 1 outputs exist
ls DataPreparing/output/*.csv
→ ✓ Found 3 SNV CSV files

# 2. Verify source FASTA files exist
ls DataPreparing/fastas/*.fasta
→ ✓ Found 3 FASTA files

# 3. Verify MitoFragilityScore directory structure
ls MitoFragilityScore/
→ ✓ Individuals/ exists
→ ✓ Sequences/ exists
```

#### Phase 3: File Copying (Minutes 2-10)
```bash
# 1. Copy FASTA files to MitoFragilityScore/Individuals/
cp DataPreparing/fastas/individual_*.fasta \
   MitoFragilityScore/Individuals/

# Result:
MitoFragilityScore/Individuals/
├── individual_1.fasta
├── individual_2.fasta
└── individual_3.fasta

# Each FASTA file is copied as-is (no modification)
# MitoFragilityScore container will read these files

# 2. Copy SNV CSV files to MitoFragilityScore/Sequences/Relative/
cp DataPreparing/output/individual_*.csv \
   MitoFragilityScore/Sequences/Relative/

# Result:
MitoFragilityScore/Sequences/Relative/
├── individual_1_snvs.csv
├── individual_2_snvs.csv
└── individual_3_snvs.csv

# These CSVs contain variant information for each individual
```

#### Phase 4: JSON Configuration Update (Minutes 10-15)
```bash
# 1. Determine individuals to process
individual_names = ["individual_1", "individual_2", "individual_3"]

# 2. Update group_file.json
# Location: MitoFragilityScore/Individuals/group_file.json
# Purpose: Tell MitoFragilityScore which individuals to analyze

# Content BEFORE:
{}  # Empty or default

# Content AFTER (embedded Python script):
{
  "individuals": {
    "individual_1": {
      "fasta_file": "individual_1.fasta",
      "group": "study_group_1",
      "status": "active"
    },
    "individual_2": {
      "fasta_file": "individual_2.fasta",
      "group": "study_group_1",
      "status": "active"
    },
    "individual_3": {
      "fasta_file": "individual_3.fasta",
      "group": "study_group_1",
      "status": "active"
    }
  },
  "metadata": {
    "created": "2026-06-15",
    "source": "DataPreparing pipeline",
    "version": "1.0"
  }
}

# 3. Update individuals_information.json
# Location: MitoFragilityScore/Individuals/individuals_information.json
# Purpose: Map individuals to reference sequences

# Content AFTER:
{
  "individuals": {
    "individual_1": {
      "reference": "g38_Mt",
      "fasta_path": "./individual_1.fasta",
      "variants_path": "../Sequences/Relative/individual_1_snvs.csv"
    },
    "individual_2": {
      "reference": "g38_Mt",
      "fasta_path": "./individual_2.fasta",
      "variants_path": "../Sequences/Relative/individual_2_snvs.csv"
    },
    "individual_3": {
      "reference": "g38_Mt",
      "fasta_path": "./individual_3.fasta",
      "variants_path": "../Sequences/Relative/individual_3_snvs.csv"
    }
  },
  "reference_sequences": {
    "g38_Mt": {
      "path": "./Reference/Homo_sapiens_assembly38.chrM.fasta",
      "name": "GRCh38 Mitochondrial Genome"
    }
  }
}
```

#### Phase 5: Verification (Minutes 15-30)
```bash
# 1. Verify all FASTA files copied correctly
ls MitoFragilityScore/Individuals/*.fasta
→ ✓ individual_1.fasta (size: 16.5 kB)
→ ✓ individual_2.fasta (size: 18.2 kB)
→ ✓ individual_3.fasta (size: 14.8 kB)

# 2. Verify all CSV files copied correctly
ls MitoFragilityScore/Sequences/Relative/*.csv
→ ✓ individual_1_snvs.csv (size: 1.2 MB)
→ ✓ individual_2_snvs.csv (size: 1.5 MB)
→ ✓ individual_3_snvs.csv (size: 0.8 MB)

# 3. Validate JSON syntax
for json_file in group_file.json individuals_information.json
  Check if valid JSON (python -m json.tool)
  → ✓ Valid JSON

# 4. Verify file counts match
Count FASTA: 3
Count CSV: 3
Count JSON entries: 3
→ All counts match ✓

# 5. Log summary
echo "Successfully prepared 3 individuals for MitoFragilityScore"
```

### Output State After Step 2

**MitoFragilityScore directory is now ready**:
```
MitoFragilityScore/
├── Individuals/
│   ├── individual_1.fasta
│   ├── individual_2.fasta
│   ├── individual_3.fasta
│   ├── group_file.json           ← CREATED/UPDATED
│   └── individuals_information.json  ← CREATED/UPDATED
├── Sequences/
│   ├── Reference/
│   │   └── Homo_sapiens_assembly38.chrM.fasta (pre-existing)
│   ├── Relative/
│   │   ├── individual_1_snvs.csv
│   │   ├── individual_2_snvs.csv
│   │   └── individual_3_snvs.csv
│   └── reference_sequence_information.json (pre-existing)
└── [other directories remain unchanged]
```

### If Step 2 Fails

**Common Issues**:
```bash
# Issue: Step 1 output files not found
Error: "No SNV CSV files in DataPreparing/output/"
Cause: Step 1 failed or didn't complete
Solution: Check Step 1 logs, fix issues, retry

# Issue: MitoFragilityScore directories missing
Error: "Directory not found: MitoFragilityScore/Individuals"
Cause: Submodule not properly initialized
Solution: git submodule update --init

# Issue: JSON parsing error
Error: "Invalid JSON in group_file.json"
Cause: Malformed JSON written by Python script
Solution: Check Python script syntax in step2 script
```

---

## Step 3: Docker Analysis

### Script: `scripts/step3_run_mitofrags_docker.slurm`

### Purpose
Execute the MitoFragilityScore Docker container to perform comprehensive fragility score analysis. This is the computationally intensive step that calculates energy values and fragility scores.

### Resource Allocation
- **CPU**: 18 cores
- **RAM**: 96 GB
- **Time limit**: 12 hours
- **Job name**: `mito_step3_docker`
- **Logs**: `logs/step3_*.log`
- **Dependency**: Only starts after Step 2 completes successfully

### What Happens Step-by-Step

#### Phase 1: Environment Setup (Minutes 0-3)
```bash
# 1. Log job information
echo "STEP 3: Run MitoFragilityScore Docker"
echo "Job ID: 12347"
echo "Depends on: Job 12346 (Step 2)"

# 2. Determine paths
REPO_ROOT = /path/to/MitoFragility
MITO_DIR = /path/to/MitoFragility/MitoFragilityScore
LOGS_DIR = /path/to/MitoFragility/logs

# 3. Check Docker daemon is accessible
docker ps
→ ✓ Docker daemon running
```

#### Phase 2: Verification (Minutes 3-5)
```bash
# 1. Verify MitoFragilityScore directory exists
ls MitoFragilityScore/
→ ✓ Directory exists

# 2. Verify input files from Step 2 exist
ls MitoFragilityScore/Individuals/*.fasta
→ ✓ Found 3 FASTA files

ls MitoFragilityScore/Sequences/Relative/*.csv
→ ✓ Found 3 SNV CSV files

# 3. Verify configuration files
ls MitoFragilityScore/Individuals/group_file.json
→ ✓ Found

ls MitoFragilityScore/Individuals/individuals_information.json
→ ✓ Found

# 4. Verify Dockerfile exists
ls MitoFragilityScore/Dockerfile
→ ✓ Found
```

#### Phase 3: Docker Image Build (Minutes 5-20)
```bash
# 1. Navigate to MitoFragilityScore directory
cd MitoFragilityScore

# 2. Build Docker image
docker build -t mitofrags:latest .

# What the Dockerfile contains:
FROM python:3.8-slim
RUN apt-get update && apt-get install -y \
    vienna-rna \
    build-essential \
    # ... other dependencies

COPY src/ /app/src/
COPY Sequences/ /app/Sequences/
COPY Individuals/ /app/Individuals/
COPY settings.json /app/

WORKDIR /app
ENTRYPOINT ["python", "src/MitoFragilityScore.py"]

# What happens:
→ Pulls base Python 3.8 image
→ Installs ViennaRNA (secondary structure prediction)
→ Installs other dependencies
→ Copies source code into container
→ Sets up working directory
→ Image size: ~2-3 GB
→ Build time: 10-15 minutes

# Result:
Successfully built image: mitofrags:latest
```

#### Phase 4: Docker Container Execution (Minutes 20-695)
```bash
# 1. Run Docker container with volume bindings
docker run \
  --cpus=18 \
  --memory=96g \
  --name=mito_analysis_run \
  --volume=/path/to/MitoFragility/MitoFragilityScore/src:/app/src:ro \
  --volume=/path/to/MitoFragility/MitoFragilityScore/Constructs:/app/Constructs:rw \
  --volume=/path/to/MitoFragility/MitoFragilityScore/Energies:/app/Energies:rw \
  --volume=/path/to/MitoFragility/MitoFragilityScore/Fragility:/app/Fragility:rw \
  --volume=/path/to/MitoFragility/MitoFragilityScore/Executions:/app/Executions:rw \
  --volume=/path/to/MitoFragility/MitoFragilityScore/Individuals:/app/Individuals:ro \
  --volume=/path/to/MitoFragility/MitoFragilityScore/Sequences:/app/Sequences:ro \
  mitofrags:latest

# Volume explanations:
# /src:ro              = Read-only source code
# /Constructs:rw       = Read-write for RNA secondary structure outputs
# /Energies:rw         = Read-write for energy calculations
# /Fragility:rw        = Read-write for fragility scores (main output)
# /Executions:rw       = Read-write for execution logs
# /Individuals:ro      = Read-only input FASTA files
# /Sequences:ro        = Read-only reference and variant information

# 2. Inside container: MitoFragilityScore.py starts
python src/MitoFragilityScore.py

# What the Python script does:

## A. Initialization
Load configuration:
  - settings.json (analysis parameters)
  - reference_sequence_information.json (reference genome)
  - group_file.json (individual groupings)
  - individuals_information.json (individual mappings)

## B. For each individual (individual_1, individual_2, individual_3):

### i. Load Data
  Load individual FASTA:
    individual_1.fasta → mitochondrial sequence (~16,500 bp)
  
  Load variants:
    individual_1_snvs.csv → 127 SNVs
    Each row: position, ref_allele, alt_allele, frequency, ...

### ii. Generate Constructs
  Create construct libraries:
    For each SNV position, create DNA fragments:
      - Fragment A: nucleotide -1000 to +1000 bp around SNV
      - Fragment B: variant sequence version
    
    Output: MitoFragilityScore/Constructs/individual_1/*.txt
            Contains: construct_1, construct_2, ... construct_127

### iii. Calculate Secondary Structures
  For each construct, run ViennaRNA:
    RNAfold construct_sequence
    
    Input: DNA construct
    Output: Secondary structure notation
      Example: .(((...)))(((...)))...
      . = unpaired nucleotide
      ( = paired with ) to right
    
    Saves for each position:
      - Minimum free energy (MFE)
      - Free energy change (ΔG)
      - Thermodynamic stability

### iv. Energy Calculations
  Calculate fragility-related energies:
    - For reference: RNAfold Homo_sapiens_assembly38.chrM.fasta
    - For variants: RNAfold individual_1_variant_seq.fasta
    
    Store results: MitoFragilityScore/Energies/individual_1/*.json
    
    Example output:
    {
      "individual_1": {
        "snv_127": {
          "position": 3447,
          "ref_sequence": "ATCGATCGATCG...",
          "alt_sequence": "ATCGTTCGATCG...",
          "ref_mfe": -125.3,
          "alt_mfe": -118.2,
          "energy_delta": 7.1,
          "stability": "increased"
        }
      }
    }

### v. Fragility Score Calculation
  For each individual:
    fragility_score = f(energy_deltas, variant_frequencies, structural_changes)
    
    Algorithm considers:
      1. Energy difference (ref vs variant)
      2. SNV frequency in population
      3. Position in functional regions
      4. Cumulative effect of multiple SNVs
    
    Result: Single fragility score per individual
    Range: 0.0 (stable) to 1.0 (unstable)
    
    Output: MitoFragilityScore/Fragility/individual_1/fragility_score.json
    
    Example:
    {
      "individual_1": {
        "fragility_score": 0.673,
        "confidence": 0.89,
        "num_snvs_analyzed": 127,
        "high_impact_variants": 14,
        "interpretation": "Moderate fragility"
      }
    }

### vi. Generate Reports
  For each individual:
    Create summary report:
      - SNV analysis
      - Energy predictions
      - Fragility score
      - Visual plots (if configured)
    
    Output: MitoFragilityScore/Fragility/individual_1/report.html

## C. Summary Analysis
  Across all individuals:
    - Average fragility score: 0.64
    - Score distribution: std=0.08
    - Population-level statistics
    
    Output: MitoFragilityScore/Fragility/population_summary.json

## D. Cleanup
  - Verify all outputs written
  - Check integrity of results
  - Log completion
  - Container exits with status 0
```

#### Phase 5: Container Completion & Cleanup (Minutes 695-700)
```bash
# 1. Verify outputs were created
ls MitoFragilityScore/Constructs/individual_*
→ ✓ Found construct files

ls MitoFragilityScore/Energies/individual_*
→ ✓ Found energy calculation outputs

ls MitoFragilityScore/Fragility/individual_*
→ ✓ Found fragility score results

# 2. Check execution logs
ls MitoFragilityScore/Executions/*
→ ✓ Execution logs present

# 3. Docker container cleanup
docker rm mito_analysis_run
→ Container removed (image remains)

# 4. Verify no errors
Check logs for exceptions
→ ✓ Completed successfully

# 5. Log step completion
echo "Step 3 complete"
echo "Duration: 12 hours"
echo "Processed: 3 individuals"
```

### Output Files Created

**Location**: `MitoFragilityScore/Constructs/`, `Energies/`, `Fragility/`, `Executions/`

```
MitoFragilityScore/
├── Constructs/
│   ├── individual_1/
│   │   ├── construct_001.txt
│   │   ├── construct_002.txt
│   │   └── ... (127 constructs)
│   ├── individual_2/
│   └── individual_3/
├── Energies/
│   ├── individual_1/
│   │   └── energy_calculations.json
│   ├── individual_2/
│   └── individual_3/
├── Fragility/
│   ├── individual_1/
│   │   ├── fragility_score.json
│   │   ├── report.html
│   │   └── details.json
│   ├── individual_2/
│   ├── individual_3/
│   └── population_summary.json
└── Executions/
    └── run_logs_*.txt
```

### If Step 3 Fails

**Common Issues**:
```bash
# Issue: Docker not available
Error: "docker: command not found"
Cause: Docker not installed or not in PATH
Solution: Install Docker or use different container runtime

# Issue: Insufficient memory during ViennaRNA calculations
Error: "MemoryError: Cannot allocate"
Cause: 96GB RAM not enough for large sequences
Solution: Increase --mem in SLURM script

# Issue: ViennaRNA installation failed in Docker build
Error: "E: Unable to locate package vienna-rna"
Cause: Dockerfile apt-get fails
Solution: Update Dockerfile dependencies, rebuild image

# Issue: Input files missing or corrupted
Error: "FileNotFoundError: individual_1.fasta"
Cause: Step 2 didn't complete successfully
Solution: Check Step 2 logs, verify file copies

# Issue: Time limit exceeded
Error: "TIMEOUT - step exceeded 12:00:00"
Cause: More individuals than expected or larger datasets
Solution: Increase --time in SLURM script (12 → 18 hours)
```

---

## Step 4: Visualization & Archive

### Script: `scripts/step4_visualize_and_archive.slurm`

### Purpose
Collect all analysis results, generate HTML visualizations, and create a compressed archive for download/storage. This is the final processing step.

### Resource Allocation
- **CPU**: 4 cores
- **RAM**: 16 GB
- **Time limit**: 2 hours
- **Job name**: `mito_step4_final`
- **Logs**: `logs/step4_*.log`
- **Dependency**: Only starts after Step 3 completes successfully

### What Happens Step-by-Step

#### Phase 1: Initialization (Minutes 0-1)
```bash
# 1. Log job information
echo "STEP 4: Visualization and Archiving"
echo "Job ID: 12348"
echo "Depends on: Job 12347 (Step 3)"

# 2. Set paths
REPO_ROOT = /path/to/MitoFragility
DATAPREP_DIR = /path/to/MitoFragility/DataPreparing
MITO_DIR = /path/to/MitoFragility/MitoFragilityScore
RESULTS_DIR = /path/to/MitoFragility/results
TIMESTAMP = 20260615_103045  # yyyymmdd_hhmmss
```

#### Phase 2: Verification (Minutes 1-5)
```bash
# 1. Verify Step 3 outputs exist
ls MitoFragilityScore/Fragility/individual_*/fragility_score.json
→ ✓ Found 3 fragility score files

ls MitoFragilityScore/Energies/
→ ✓ Energy calculation directory present

ls MitoFragilityScore/Constructs/
→ ✓ Construct directory present

# 2. Verify DataPreparing outputs exist
ls DataPreparing/output/*.csv
→ ✓ Found 3 SNV CSV files

# 3. Create results directory
mkdir -p results/
```

#### Phase 3: HTML Visualization Generation (Minutes 5-30)
```bash
# 1. Generate individual fragility reports
For each individual (individual_1, individual_2, individual_3):
  
  Create HTML file: results/individual_1_fragility_report.html
  
  Content includes:
    - Individual metadata
    - Fragility score: 0.673
    - Confidence level: 0.89
    - SNV analysis:
      * Number of SNVs: 127
      * High-impact variants: 14
      * Frequency distribution plot (interactive)
    - Energy calculations:
      * Average ΔG: 7.1 kcal/mol
      * Range: 2.3 to 15.8 kcal/mol
      * Energy distribution histogram
    - Structural predictions:
      * RNA secondary structures (for top variants)
      * Interactive 2D structure viewer
    - Risk assessment:
      * Population comparison
      * Percentile ranking
      * Clinical interpretation

# 2. Generate population summary report
Create HTML file: results/population_summary.html

Content includes:
  - Overview statistics:
    * Number of individuals: 3
    * Average fragility score: 0.64
    * Fragility distribution plot
  - Variant analysis:
    * Total unique SNVs: 312
    * Most common variants
    * Impact distribution
  - Comparative analysis:
    * Individual comparison charts
    * Outlier identification
    * Group statistics

# 3. Generate interactive plots (using Plotly)
For each metric:
  Create interactive HTML plot:
    - Hover tooltips
    - Zoom/pan controls
    - Download option
    
  Plots include:
    - Fragility score comparison (bar chart)
    - Energy distribution (box plots)
    - SNV frequency vs impact (scatter plot)
    - Cumulative effect plot
```

#### Phase 4: Archive Creation (Minutes 30-50)
```bash
# 1. Create archive directory structure
results/
└── analysis_20260615_103045/  # Creates timestamp-specific directory
    ├── metadata.json
    ├── fragility_scores.json
    ├── individual_1/
    │   ├── report.html
    │   ├── fragility_score.json
    │   ├── snvs.csv
    │   ├── energies.json
    │   └── constructs/
    ├── individual_2/
    ├── individual_3/
    ├── population_summary.html
    ├── plots/
    │   ├── fragility_distribution.html
    │   ├── energy_comparison.html
    │   └── snv_analysis.html
    ├── logs/
    │   ├── step1.log
    │   ├── step2.log
    │   ├── step3.log
    │   └── orchestrator.log
    └── README.txt

# 2. Create metadata file
results/analysis_20260615_103045/metadata.json:
{
  "analysis_id": "analysis_20260615_103045",
  "timestamp": "2026-06-15T10:30:45Z",
  "pipeline_version": "1.0",
  "individuals_processed": 3,
  "total_snvs": 312,
  "average_fragility_score": 0.64,
  "execution_times": {
    "step1_snv_generation": 360,      # minutes
    "step2_prepare_input": 60,
    "step3_docker_analysis": 695,
    "step4_visualization": 50
  },
  "output_files": {
    "fragility_scores": 3,
    "html_reports": 4,
    "energy_calculations": 3,
    "construct_files": 381
  }
}

# 3. Create tar.gz archive
tar --create \
    --gzip \
    --file=results/analysis_20260615_103045.tar.gz \
    analysis_20260615_103045/

# What gets compressed:
  - All HTML reports and interactive plots
  - All JSON data files
  - All CSV files
  - All logs
  - Metadata
  
# Result:
  analysis_20260615_103045.tar.gz
  Size: ~150-300 MB (depending on data)
  Compression: 30-40% (logs compress well)

# 4. Generate archive checksum (for integrity verification)
sha256sum analysis_20260615_103045.tar.gz \
  > analysis_20260615_103045.tar.gz.sha256

# Example output:
# a3b7d8e2c1f0b4a9d5e7c3b1a0f9e8d7c6b5a4f3e2d1c0b9a8f7e6d5c4b3a2
# analysis_20260615_103045.tar.gz
```

#### Phase 5: Summary Report Generation (Minutes 50-110)
```bash
# 1. Create summary text report
results/analysis_20260615_103045/SUMMARY.txt:

═════════════════════════════════════════════════════════════
MitoFragility Analysis Summary Report
═════════════════════════════════════════════════════════════

Analysis ID: analysis_20260615_103045
Timestamp: 2026-06-15 10:30:45
Total Duration: 21 hours 5 minutes

ANALYSIS OVERVIEW
─────────────────
Individuals Processed: 3
  - individual_1: 127 SNVs
  - individual_2: 143 SNVs
  - individual_3: 102 SNVs
Total SNVs: 372
Total SNVs (unique): 312

FRAGILITY SCORES
────────────────
Population Average: 0.64 (±0.08)

By Individual:
  individual_1: 0.673 (Confidence: 0.89, Moderate fragility)
  individual_2: 0.621 (Confidence: 0.92, Moderate fragility)
  individual_3: 0.608 (Confidence: 0.87, Moderate fragility)

ENERGY ANALYSIS
───────────────
Average ΔG (energy difference): 7.1 kcal/mol
Range: 2.3 - 15.8 kcal/mol
Destabilizing variants: 34 (11.2%)
Stabilizing variants: 278 (88.8%)

EXECUTION DETAILS
─────────────────
Step 1 - SNV Generation: 6h 00m (success)
Step 2 - Prepare Input: 1h 00m (success)
Step 3 - Docker Analysis: 11h 35m (success)
Step 4 - Visualization: 2h 30m (success)

OUTPUTS GENERATED
─────────────────
✓ HTML Reports: 4
  - individual_1_fragility_report.html
  - individual_2_fragility_report.html
  - individual_3_fragility_report.html
  - population_summary.html

✓ Interactive Plots: 5
  - fragility_distribution.html
  - energy_comparison.html
  - snv_analysis.html
  - construct_impact.html
  - structural_predictions.html

✓ Data Files:
  - fragility_scores.json
  - energy_calculations.json
  - variant_annotations.json
  - population_statistics.json

✓ Logs:
  - orchestrator.log
  - step1_analysis.log
  - step2_prepare.log
  - step3_docker.log
  - step4_visualization.log

ARCHIVE INFORMATION
───────────────────
Archive File: analysis_20260615_103045.tar.gz
Uncompressed Size: 450 MB
Compressed Size: 180 MB
Compression Ratio: 40%
Checksum: a3b7d8e2c1f0b4a9d5e7c3b1a0f9e8d7c6b5a4f3e2d1c0b9a8f7e6d5c4b3a2

RECOMMENDATIONS
───────────────
Based on analysis results:

1. individual_1 shows elevated fragility (0.673)
   → 14 high-impact variants identified
   → Consider functional validation of top variants

2. Energy differences are minor across population
   → Suggests relatively stable mitochondrial sequences
   → Most variants have minimal structural impact

3. No population outliers detected
   → All individuals within expected range
   → Results suitable for group-level comparisons

NEXT STEPS
──────────
1. Download and extract analysis_20260615_103045.tar.gz
2. Open population_summary.html in web browser
3. Review individual reports for detailed analysis
4. Check logs if any issues occurred

═════════════════════════════════════════════════════════════

# 2. Write README for archive contents
results/analysis_20260615_103045/README.txt:

CONTENTS OF THIS ARCHIVE
────────────────────────

individual_1/
  └── fragility_score.json      - Raw fragility score data
  └── report.html                - Visual report (open in browser)
  └── snvs.csv                   - SNV list for this individual
  └── energies.json              - Energy calculations
  └── constructs/                - RNA secondary structure predictions

individual_2/
  └── [same structure as individual_1]

individual_3/
  └── [same structure as individual_1]

population_summary.html           - Overall analysis summary
plots/
  └── Various interactive HTML visualizations

metadata.json                     - Machine-readable metadata
SUMMARY.txt                       - This summary report
fragility_scores.json             - All fragility scores in JSON format

logs/
  └── Step-by-step execution logs for troubleshooting
```

#### Phase 6: Completion & Cleanup (Minutes 110-120)
```bash
# 1. Verify archive integrity
tar --test-label --gzip --file=results/analysis_20260615_103045.tar.gz
→ ✓ Archive is valid

# 2. Verify checksum
sha256sum --check analysis_20260615_103045.tar.gz.sha256
→ ✓ Checksum matches

# 3. Log final statistics
echo "Analysis complete"
echo "─────────────────"
echo "Total individuals: 3"
echo "Total SNVs: 312"
echo "Archive location: results/analysis_20260615_103045.tar.gz"
echo "Summary: results/ANALYSIS_SUMMARY.txt"

# 4. Create final status file
results/LATEST_ANALYSIS.txt:
analysis_20260615_103045

# This allows quick reference to the most recent analysis

# 5. Job completion
echo "STEP 4 COMPLETE"
exit 0
```

### Output Files Created

**Location**: `results/`

```
results/
├── analysis_20260615_103045.tar.gz           # Main archive (~180 MB)
├── analysis_20260615_103045.tar.gz.sha256    # Checksum file
├── LATEST_ANALYSIS.txt                       # Points to latest analysis
└── analysis_20260615_103045/                 # Uncompressed contents
    ├── metadata.json
    ├── SUMMARY.txt
    ├── README.txt
    ├── fragility_scores.json
    ├── individual_1/
    │   ├── report.html
    │   ├── fragility_score.json
    │   ├── snvs.csv
    │   └── energies.json
    ├── individual_2/
    ├── individual_3/
    ├── population_summary.html
    ├── plots/
    │   ├── fragility_distribution.html
    │   ├── energy_comparison.html
    │   └── snv_analysis.html
    └── logs/
        ├── orchestrator.log
        ├── step1.log
        ├── step2.log
        └── step3.log
```

### If Step 4 Fails

**Common Issues**:
```bash
# Issue: Visualization libraries not found
Error: "ModuleNotFoundError: No module named 'plotly'"
Cause: Python dependencies not installed
Solution: pip install plotly kaleido in Step 4

# Issue: Disk space insufficient
Error: "No space left on device"
Cause: Results too large for disk
Solution: Remove older archives, increase storage

# Issue: HTML generation fails
Error: "Cannot generate HTML from data"
Cause: Corrupted input data from Step 3
Solution: Check Step 3 output files, verify integrity

# Issue: Archive creation fails
Error: "tar: command not found"
Cause: tar not available on system
Solution: Install tar or use Python tarfile module
```

---

## Monitoring Execution

### Real-Time Monitoring

#### Check Job Status
```bash
# List all pipeline jobs
squeue -u $USER

# Output:
# JOBID PARTITION  NAME  USER STATE  TIME NODES CPUS
# 12345     normal step1  user RUNNING 1:23     1    8
# 12346     normal step2  user PENDING 0:00     1    4
# 12347     normal step3  user PENDING 0:00     1   18
# 12348     normal step4  user PENDING 0:00     1    4

# Check specific job
squeue -j 12345

# Get job details
scontrol show job 12345
```

#### View Logs in Real-Time
```bash
# Watch Step 1 progress
tail -f logs/step1_12345.log

# Monitor all logs simultaneously
tail -f logs/*.log

# Count processed records
grep "Processing" logs/step1_*.log | wc -l
```

#### Check Resource Usage
```bash
# During execution (while job is running)
sstat -j 12345.batch \
  --format=JobID,AveCPU,AvePages,AveRSS,MaxRSS

# Output shows actual memory usage vs allocated

# Check job efficiency
seff 12345
# Shows CPU efficiency, memory usage, time efficiency
```

### Handling Job Failures

#### If a Job Fails
```bash
# 1. Check job status
squeue -j 12345  # Should show FAILED or CANCELLED

# 2. Check error logs
cat logs/errors_step1_12345.log

# 3. Get exit code
sacct -j 12345 --format=JobID,State,ExitCode

# 4. Identify the issue
# Look for keywords: Error, Exception, Failed, Timeout, OutOfMemory

# 5. Fix the issue
# Edit SLURM script if needed:
#SBATCH --mem=64G  (increase if OOM)
#SBATCH --time=12:00:00  (increase if timeout)

# 6. Resubmit failed step
sbatch scripts/step1_dataprep_snv_generation.slurm

# 7. For dependent jobs, specify new dependency
sbatch --dependency=afterok:12345_NEW \
  scripts/step2_prepare_mitofrags_input.slurm
```

#### Cancel Running Jobs
```bash
# Cancel single job
scancel 12345

# Cancel all jobs matching pattern
scancel --name=mito_*

# Cancel all user's jobs
scancel -u $USER
```

---

## Output Interpretation

### Understanding Fragility Scores

**Range**: 0.0 (stable) to 1.0 (unstable)

```
0.0 - 0.3:  Low fragility (stable mitochondria)
0.3 - 0.6:  Moderate fragility (normal variation)
0.6 - 0.8:  High fragility (potential dysfunction)
0.8 - 1.0:  Very high fragility (likely dysfunction)
```

### Interpreting Energy Metrics

**ΔG (Energy Difference)**:
- **Negative ΔG**: Variant is more stable than reference
- **Positive ΔG**: Variant is less stable (destabilizing)
- **Magnitude**: Larger absolute value = bigger structural change

**Example**:
```
SNV at position 3447:
  Reference structure: ATCG... → ΔG = -125.3 kcal/mol
  Variant structure: ATCG... → ΔG = -118.2 kcal/mol
  ΔG difference: +7.1 kcal/mol (destabilizing)
  Interpretation: Variant slightly destabilizes structure
```

### Confidence Scores

**Interpretation**:
- `0.95 - 1.00`: Very confident prediction
- `0.85 - 0.95`: Confident prediction
- `0.70 - 0.85`: Moderately confident
- `< 0.70`: Low confidence (review manually)

### Accessing Results

#### Download Archive
```bash
# From local machine
scp user@cluster:MitoFragility/results/analysis_*.tar.gz ./

# Extract
tar --extract --gzip --file=analysis_*.tar.gz

# Or download via web interface if available
```

#### View HTML Reports
```bash
# Extract archive
tar -xzf analysis_20260615_103045.tar.gz

# Open in browser
open analysis_20260615_103045/population_summary.html
# or
firefox analysis_20260615_103045/population_summary.html
```

#### Parse JSON Data (Python)
```python
import json

# Load fragility scores
with open('analysis_20260615_103045/fragility_scores.json') as f:
    scores = json.load(f)

# Access individual score
print(scores['individual_1']['fragility_score'])  # 0.673

# Load energy calculations
with open('analysis_20260615_103045/energy_calculations.json') as f:
    energies = json.load(f)

# Analyze
for ind, data in scores['individuals'].items():
    print(f"{ind}: {data['fragility_score']:.3f}")
```

---

## Troubleshooting Summary

### Common Issues by Step

| Issue | Step | Solution |
|-------|------|----------|
| No FASTA files | 0 (pre-check) | Add FASTA files to DataPreparing/fastas/ |
| Python not found | 1 | Install Python 3.8+ |
| Out of memory | 1 or 3 | Increase --mem in SLURM script |
| Time limit exceeded | Any | Increase --time in SLURM script |
| Docker not available | 3 | Install Docker or use alternative |
| Dependency fails | Any | Check previous step logs |
| Archive creation fails | 4 | Check disk space |
| Files not found | 2 | Verify Step 1 completed successfully |

---

## Performance Tips

### Optimize Execution Time
```bash
# 1. Pre-compile Docker image before submitting
cd MitoFragilityScore
docker build -t mitofrags:latest .
# This saves 10-15 minutes in Step 3

# 2. Use fast I/O (local SSD if available)
# Modify paths to use /local/ or /tmp/ for intermediate files

# 3. Disable unnecessary logging
# Comment out verbose logging in Python scripts
```

### Monitor Resource Efficiency
```bash
# Check actual vs allocated resources
seff 12345

# Example output:
# Job ID: 12345
# Cluster: mycluster
# User/Group: user/group
# State: COMPLETED (exit code 0)
# Cores: 8
# CPU Utilized: 05:12:00
# CPU Allocated: 48:00:00
# CPU Efficiency: 10.83%
# Memory Utilized: 28.45 GB
# Memory Allocated: 32.00 GB
# Memory Efficiency: 88.91%

# If efficiency low, adjust future resource requests
```

---

## Conclusion

The MitoFragility pipeline automates a complex multi-stage analysis from DNA sequences to fragility scores. Each stage builds on the previous, with SLURM dependencies ensuring proper execution order and error handling.

For detailed information on individual components:
- DataPreparing: See `DataPreparing/README.md`
- MitoFragilityScore: See `MitoFragilityScore/readme.md`
- Configuration: See `config/pipeline_config.conf`
