# MitoFragility Pipeline

Complete automated pipeline for mitochondrial fragility score analysis combining DataPreparing SNV generation with MitoFragilityScore Docker analysis.

**Root Repository**: https://github.com/olegpecheneg/mitofragility_pipeline

This is a **wrapper repository** using Git submodules:
- `DataPreparing/` — SNV generation pipeline (submodule)
- `MitoFragilityScore/` — Docker-based fragility scoring (submodule)

## 📋 Table of Contents

1. [Repository Structure](#repository-structure)
2. [Quick Start](#quick-start)
3. [System Requirements](#system-requirements)
4. [Installation](#installation)
5. [Project Structure](#project-structure)
6. [How to Use](#how-to-use)
7. [Pipeline Architecture](#pipeline-architecture)
8. [Troubleshooting](#troubleshooting)
9. [Documentation](#documentation)

---

## 🏗️ Repository Structure

This root wrapper repository integrates two independent Git repositories as submodules:

```
MitoFragility/
├── .git/                      # Root wrapper git repository
├── .gitmodules                # Submodule configuration
├── README.md                  # This file
├── DataPreparing/             # Submodule: SNV generation (your repo)
│   └── .git/                  # Independent DataPreparing repository
├── MitoFragilityScore/        # Submodule: Docker analysis tool (external)
│   └── .git/                  # Independent MitoFragilityScore repository
├── scripts/                   # SLURM orchestration scripts
│   ├── orchestrate_pipeline.slurm
│   ├── step1_dataprep_snv_generation.slurm
│   ├── step2_prepare_mitofrags_input.slurm
│   ├── step3_run_mitofrags_docker.slurm
│   ├── step4_visualize_and_archive.slurm
│   ├── bootstrap_wrapper.sh
│   └── bootstrap_wrapper.ps1
├── config/                    # Pipeline configuration
└── {logs,results}/            # Pipeline outputs (gitignored)
```

### Cloning and Initialization

To clone this wrapper with all submodules:

```bash
git clone --recursive https://github.com/olegpecheneg/mitofragility_pipeline
cd MitoFragility
```

If you already cloned without `--recursive`, initialize submodules:

```bash
git submodule init
git submodule update --recursive
```

Or run the automatic bootstrap script:

```bash
# Bash
bash scripts/bootstrap_wrapper.sh

# PowerShell
.\scripts\bootstrap_wrapper.ps1
```

---

## 🚀 Quick Start

### 1. Clone with submodules

```bash
git clone --recursive https://github.com/olegpecheneg/mitofragility_pipeline MitoFragility
cd MitoFragility
```

### 2. Prepare input data

Place your FASTA files in `DataPreparing/fastas/`:

```bash
cp your_sequences/*.fasta DataPreparing/fastas/
```

### 3. Run the pipeline

```bash
sbatch scripts/orchestrate_pipeline.slurm
```

### 4. Monitor progress

```bash
squeue -j <job_id>
tail -f logs/*.log
```

Results will be in `results/` directory.

---

## 💻 System Requirements

### Required Software
- **SLURM** (job scheduler) - for cluster execution
- **Docker** - for running MitoFragilityScore container
- **Python 3.8+** - for DataPreparing pipeline
- **Git** - for version control

### Python Dependencies
- numpy
- pandas
- matplotlib
- plotly
- mplcursors
- mpld3
- biopython

### Hardware Recommendations
- **CPU**: 32+ cores total
- **RAM**: 128+ GB total
- **Storage**: 500 GB+ for analysis

### Optional
- ViennaRNA (for advanced analyses)
- Docker Compose (for container management)

---

## 📦 Installation

### Step 1: Clone Repository with Submodules

```bash
# Clone this wrapper repository with all submodules
git clone --recursive https://github.com/olegpecheneg/mitofragility_pipeline MitoFragility
cd MitoFragility
```

If you already cloned without `--recursive`, initialize submodules now:

```bash
git submodule init
git submodule update --recursive
```

Or run the automatic bootstrap script (Windows/Linux):

```bash
# Linux/Mac with Bash
bash scripts/bootstrap_wrapper.sh

# Windows with PowerShell
.\scripts\bootstrap_wrapper.ps1
```

### Step 2: Verify Directory Structure

Ensure you have this structure:

```
MitoFragility/
├── DataPreparing/          # SNV generation and analysis
│   ├── dataprep/           # Python modules
│   ├── config/             # Configuration files
│   ├── fastas/             # Input FASTA files
│   ├── input/              # Processed input files
│   ├── output/             # Generated outputs
│   ├── raw_data/           # Raw SNP data (to be added)
│   ├── logs/               # Pipeline logs
│   └── requirements.txt    # Python dependencies
│
├── MitoFragilityScore/     # Colleague's Docker-based tool
│   ├── src/                # Application code
│   ├── Individuals/        # Input: individual sequences
│   ├── Sequences/          # Reference and relative sequences
│   ├── Constructs/         # Output: generated constructs
│   ├── Energies/           # Output: energy calculations
│   ├── Fragility/          # Output: fragility scores
│   ├── Dockerfile          # Container definition
│   └── settings.json       # Pipeline settings
│
├── scripts/                # SLURM orchestration scripts
│   ├── orchestrate_pipeline.slurm
│   ├── step1_dataprep_snv_generation.slurm
│   ├── step2_prepare_mitofrags_input.slurm
│   ├── step3_run_mitofrags_docker.slurm
│   └── step4_visualize_and_archive.slurm
│
├── config/                 # Project-level configuration
├── logs/                   # Centralized logs
└── results/                # Final outputs
```

### Step 3: Configure Python Environment

```bash
cd DataPreparing

# Create virtual environment
python3 -m venv .venv

# Activate it
source .venv/bin/activate  # Linux/macOS
# or
.venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt
```

### Step 4: Prepare Input Data

Place your input FASTA files in:
```
DataPreparing/fastas/
```

Example:
```
DataPreparing/fastas/
├── individual_1.fasta
├── individual_2.fasta
└── individual_3.fasta
```

### Step 5: Verify Docker Setup

```bash
docker --version
cd MitoFragilityScore
docker build -t mitofrags:latest .
```

---

## 📂 Project Structure Explanation

### DataPreparing/

**Purpose**: Generate SNV (Single Nucleotide Variant) files and perform initial statistical analysis.

**Key Components**:
- `dataprep/` - Python modules for:
  - `data_loader.py` - Load and parse input data
  - `snv_filter.py` - Filter and validate SNVs
  - `stats_utils.py` - Statistical analysis
  - `plots.py` - Visualization functions
  - `html_generator.py` - Generate HTML reports
  - `runner.py` - Main execution logic

**Configuration**:
- `config/pipeline_config.conf` - Pipeline parameters
- `requirements.txt` - Python dependencies

**Directories**:
- `fastas/` - **[INPUT]** Individual FASTA sequences
- `raw_data/` - **[INPUT]** Raw SNP variant data
- `input/` - **[INTERNAL]** Processed input files
- `output/` - **[OUTPUT]** Generated SNV files and analysis
- `logs/` - **[LOGS]** Execution logs

### MitoFragilityScore/

**Purpose**: Calculate fragility scores using Docker container (colleague's code).

**Do Not Push**: This is colleague's code - never push changes to this directory.

**Input Structure**:
```
Individuals/
├── *.fasta                           # Individual genome sequences
├── group_file.json                   # Group definitions
└── individuals_information.json      # Individual→reference mapping

Sequences/
├── Reference/
│   └── *.fasta                       # Reference genomes (g38_Mt, etc.)
└── Relative/
    └── *.csv                         # Mutation sequences in CSV format
```

**Output Structure**:
```
Constructs/        # Generated DNA constructs
Energies/          # Calculated energy values
Fragility/         # Fragility scores
Executions/        # Execution logs and metadata
```

### scripts/

**Purpose**: SLURM orchestration for cluster execution.

**Files**:
1. `orchestrate_pipeline.slurm` - Master orchestrator (run this!)
2. `step1_dataprep_snv_generation.slurm` - Run DataPreparing
3. `step2_prepare_mitofrags_input.slurm` - Prepare input for Docker
4. `step3_run_mitofrags_docker.slurm` - Run Docker analysis
5. `step4_visualize_and_archive.slurm` - Generate visualizations & archive

---

## 🎯 How to Use

### Option 1: Automated Pipeline (Recommended)

Submit the complete orchestrated pipeline:

```bash
cd /path/to/MitoFragility
sbatch scripts/orchestrate_pipeline.slurm
```

**What happens**:
1. Orchestrator validates environment
2. Submits Step 1 (DataPreparing SNV generation)
3. Step 2 starts after Step 1 completes (prepare input)
4. Step 3 starts after Step 2 completes (Docker analysis)
5. Step 4 starts after Step 3 completes (visualization & archive)

**Monitor progress**:
```bash
# Check job status
squeue

# View all logs
tail -f logs/*.log

# View specific stage
tail -f logs/step1_*.log
tail -f logs/step2_*.log
tail -f logs/step3_*.log
tail -f logs/step4_*.log
```

### Option 2: Manual Step Execution

Run each step individually:

```bash
# Step 1: Generate SNVs
sbatch scripts/step1_dataprep_snv_generation.slurm

# Wait for completion, then Step 2
sbatch scripts/step2_prepare_mitofrags_input.slurm

# Wait for completion, then Step 3
sbatch scripts/step3_run_mitofrags_docker.slurm

# Wait for completion, then Step 4
sbatch scripts/step4_visualize_and_archive.slurm
```

### Option 3: Local/Debug Execution

Run DataPreparing locally:

```bash
cd DataPreparing
source .venv/bin/activate
python run_pipeline.py
```

---

## 🏗️ Pipeline Architecture

### Execution Flow

```
INPUT DATA
    ↓
┌─────────────────────────────────────┐
│ STEP 1: DataPreparing (6 hours)     │
│ - Reads FASTA files                 │
│ - Processes SNP data                │
│ - Generates SNV CSV files           │
│ - Outputs: output/*.csv             │
└─────────────────────────────────────┘
    ↓
┌─────────────────────────────────────┐
│ STEP 2: Prepare Input (1 hour)      │
│ - Copy FASTA→MitoFragilityScore/    │
│ - Copy CSV→Sequences/Relative/      │
│ - Update JSON configuration         │
└─────────────────────────────────────┘
    ↓
┌─────────────────────────────────────┐
│ STEP 3: Docker Analysis (12 hours)  │
│ - Build Docker image (if needed)    │
│ - Run analysis in container         │
│ - Outputs: Energies/, Fragility/    │
└─────────────────────────────────────┘
    ↓
┌─────────────────────────────────────┐
│ STEP 4: Visualize & Archive (2 hrs) │
│ - Generate HTML visualizations      │
│ - Collect all results               │
│ - Create compressed archive         │
│ - Generate summary report           │
└─────────────────────────────────────┘
    ↓
FINAL RESULTS (in results/ directory)
```

### Data Flow

```
DataPreparing/
├── fastas/ (input) ──→ SNV analysis ──→ output/*.csv
│                                            ↓
MitoFragilityScore/                     Step 2: Copy/update
├── Individuals/ ←─────────────────────────┘
├── Sequences/Relative/ ←─ (SNV CSV files)
│                                ↓
Docker Container                 │
├── Process sequences    ←────────┘
├── Calculate energies
├── Score fragility
│                                ↓
├── Outputs:                 Step 4: Collect
│  ├── Energies/          ────────→ results/
│  ├── Fragility/         ────────→ archive
│  ├── Constructs/        ────────→ summary
│  └── Executions/        ────────→ reports
```

### Expected Output

```
results/
├── analysis_20260615_143022.tar.gz    # Compressed archive
├── analysis_20260615_143022.txt       # Summary report
└── analysis_20260615_143022/
    ├── 01_dataprep_output/
    │   ├── *.csv
    │   └── *.html
    ├── 02_mitofrags_energies/
    │   └── *.csv
    ├── 02_mitofrags_fragility/
    │   └── *.csv
    ├── config/
    │   ├── pipeline_config.conf
    │   ├── mitofrags_settings.json
    │   └── mitofrags_config.py
    └── logs/
        └── execution_*.log
```

---

## 🔧 Configuration

### DataPreparing Configuration

Edit `config/pipeline_config.conf`:

```ini
# Paths
DATA_DIR=./raw_data
OUTPUT_DIR=./output
LOG_DIR=./logs

# Parameters
MIN_SNV_COUNT=5
MAX_ENERGY_CUTOFF=10.0
```

### MitoFragilityScore Configuration

Edit `MitoFragilityScore/src/settings.json`:

```json
{
    "PipelineExecutionID": "Production Run",
    "PipelineProcessesToRun": [1, 2, 3, 4, 5, 6],
    "ReferenceSequence": ["g38_Mt", "Short_Test"],
    "IndividualsGroup": "Test_group",
    "Construct Generation Specifications": {
        "CenterStepSize": 50,
        "Loop1StepSize": 50
    }
}
```

### SLURM Configuration

Edit resource requirements in each `scripts/stepN_*.slurm`:

```bash
#SBATCH --cpus-per-task=8      # CPU cores
#SBATCH --mem=32G              # RAM
#SBATCH --time=06:00:00        # Max runtime
```

---

## 🐛 Troubleshooting

### Problem: "No FASTA files found"

**Solution**: Add FASTA files to `DataPreparing/fastas/`:
```bash
cp your_sequences/*.fasta DataPreparing/fastas/
```

### Problem: Docker not found

**Solution**: Install Docker or use Python mode:
```bash
docker --version
# If not installed: sudo apt-get install docker.io
```

### Problem: Python virtual environment error

**Solution**: Recreate it:
```bash
cd DataPreparing
rm -rf .venv
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Problem: SLURM job fails

**Solution**: Check logs:
```bash
tail -f logs/stepN_*.log
tail -f logs/errors_stepN_*.log
```

### Problem: Insufficient memory

**Solution**: Reduce job resources or request higher allocation:
```bash
# Edit scripts/stepN_*.slurm
#SBATCH --mem=96G    # Increase this
#SBATCH --time=24:00:00  # Or this
```

---

## 📚 Documentation

### Key Files

- `DataPreparing/dataprep/main.py` - Core analysis logic
- `DataPreparing/dataprep/runner.py` - Orchestration
- `MitoFragilityScore/readme.md` - Docker tool documentation
- `MitoFragilityScore/src/MitoFragilityScore.py` - Docker entry point

### Important Notes

**DataPreparing Repository**:
- GitHub: https://github.com/olegpecheneg/study
- Branch: `refactoring/dataprep-modularization`
- Remote: origin/refactoring/dataprep-modularization

**MitoFragilityScore Repository**:
- GitHub: https://github.com/NathanFiorellino/MitoFragilityScore
- **⚠️ DO NOT PUSH** - This is colleague's code!
- Remote: origin/main

### Root Wrapper Repository

This workspace can operate as a root wrapper repository for the full pipeline. It keeps `DataPreparing/` under version control and treats `MitoFragilityScore/` as an external clone.

To initialize or update the external tool, run:
```bash
bash scripts/bootstrap_mitofragility_score.sh
```

If you need to replace the reference sequence information file:
```bash
bash scripts/bootstrap_mitofragility_score.sh --ref-info /path/to/reference_sequence_information.json
```

If you prefer PowerShell on Windows:
```powershell
.
`scripts\bootstrap_mitofragility_score.ps1`
```

This approach allows a single top-level workspace layout without tracking the colleague-owned `MitoFragilityScore/` repository in the root repository.

---

## 📋 Common Tasks

### Run pipeline with custom parameters

Edit `config/pipeline_config.conf` before submitting:

```bash
# Backup original
cp config/pipeline_config.conf config/pipeline_config.conf.bak

# Edit
nano config/pipeline_config.conf

# Run
sbatch scripts/orchestrate_pipeline.slurm
```

### Download results from cluster

```bash
scp -r user@cluster:~/MitoFragility/results/* ./local_results/
```

### Clean up outputs

```bash
# Remove old results (keep last 3)
ls -t results/ | tail -n +4 | xargs rm -r

# Clear logs
rm logs/*.log
```

### Check pipeline status

```bash
# All jobs
squeue -u $USER

# Specific stage
squeue -j <job_id>

# Job history
sacct -j <job_id>
```

---

## ✅ Validation Checklist

Before running the pipeline:

- [ ] Python 3.8+ installed
- [ ] Docker installed and accessible
- [ ] SLURM available on cluster
- [ ] Input FASTA files in `DataPreparing/fastas/`
- [ ] Python virtual environment created
- [ ] Dependencies installed (`requirements.txt`)
- [ ] SLURM scripts are executable
- [ ] Sufficient disk space (~500 GB)
- [ ] CPU cores available (recommend 32+)
- [ ] RAM available (recommend 128+ GB)

---

## 📞 Support

For issues:

1. Check logs: `tail -f logs/*.log`
2. Review this README
3. Check individual tool documentation:
   - `MitoFragilityScore/readme.md`
   - `DataPreparing/README_DATAPREP.md` (if available)
4. Contact pipeline maintainer

---

## 📝 License

- **DataPreparing**: See `DataPreparing/` repository
- **MitoFragilityScore**: See `MitoFragilityScore/` repository
- **Pipeline Scripts**: See LICENSE file

---

**Last Updated**: June 15, 2026
**Version**: 1.0.0
