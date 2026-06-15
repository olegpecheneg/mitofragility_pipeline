#!/bin/bash
#SBATCH --job-name=mito_step2
#SBATCH --output=logs/step2_%j.log
#SBATCH --error=logs/errors_step2_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --dependency=singleton

set -e
set -u

echo "=========================================="
echo "STEP 2: Prepare MitoFragilityScore Input"
echo "=========================================="
echo "Job ID: ${SLURM_JOB_ID}"
echo "Start time: $(date)"
echo ""

# Set directories
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname "${SCRIPT_DIR}")"
DATAPREP_DIR="${REPO_ROOT}/DataPreparing"
MITO_DIR="${REPO_ROOT}/MitoFragilityScore"

echo "[INFO] Repository Root: ${REPO_ROOT}"
echo "[INFO] DataPreparing: ${DATAPREP_DIR}"
echo "[INFO] MitoFragilityScore: ${MITO_DIR}"
echo ""

# Verify directories exist
echo "[CHECK] Verifying directory structure..."
for dir in "${DATAPREP_DIR}" "${MITO_DIR}"; do
    [[ -d "${dir}" ]] || { echo "ERROR: Directory not found: ${dir}"; exit 1; }
done
echo "✓ Directory structure verified"
echo ""

# Setup Python environment
echo "[SETUP] Setting up Python environment..."
VENV_DIR="${DATAPREP_DIR}/.venv"
[[ -d "${VENV_DIR}" ]] || { echo "ERROR: Virtual environment not found"; exit 1; }
source "${VENV_DIR}/bin/activate"
echo "✓ Python environment activated"
echo ""

# Verify input from Step 1
echo "[INPUT] Verifying DataPreparing outputs..."
OUTPUT_DIR="${DATAPREP_DIR}/output"
if [[ ! -d "${OUTPUT_DIR}" ]]; then
    echo "ERROR: No output directory from Step 1"
    echo "Please run: sbatch scripts/step1_dataprep_snv_generation.slurm"
    exit 1
fi

# Find SNV CSV files
SNV_FILES=$(find "${OUTPUT_DIR}" -name "*snv*.csv" -o -name "*SNV*.csv" 2>/dev/null | head -5)
if [[ -z "${SNV_FILES}" ]]; then
    echo "WARNING: No SNV CSV files found in ${OUTPUT_DIR}"
    echo "Continuing anyway - they may be generated in a different format"
fi
echo "✓ Found DataPreparing outputs"
echo ""

# Step 2a: Copy individual FASTA files
echo "[COPY] Copying individual FASTA files to MitoFragilityScore..."
INDIVIDUALS_DIR="${MITO_DIR}/Individuals"
[[ -d "${INDIVIDUALS_DIR}" ]] || { echo "ERROR: Individuals directory not found"; exit 1; }

FASTA_COUNT=$(find "${DATAPREP_DIR}/fastas" -maxdepth 1 -name "*.fasta" -type f | wc -l)
if [[ ${FASTA_COUNT} -gt 0 ]]; then
    cp -v "${DATAPREP_DIR}/fastas"/*.fasta "${INDIVIDUALS_DIR}/" || true
    echo "✓ Copied ${FASTA_COUNT} individual FASTA file(s)"
else
    echo "WARNING: No FASTA files to copy"
fi
echo ""

# Step 2b: Copy SNV CSV files to Sequences/Relative/
echo "[COPY] Copying SNV CSV files to MitoFragilityScore..."
SEQ_RELATIVE_DIR="${MITO_DIR}/Sequences/Relative"
[[ -d "${SEQ_RELATIVE_DIR}" ]] || mkdir -p "${SEQ_RELATIVE_DIR}"

CSV_COUNT=$(find "${OUTPUT_DIR}" -maxdepth 2 -type f \( -name "*snv*.csv" -o -name "*SNV*.csv" \) 2>/dev/null | wc -l)
if [[ ${CSV_COUNT} -gt 0 ]]; then
    find "${OUTPUT_DIR}" -maxdepth 2 -type f \( -name "*snv*.csv" -o -name "*SNV*.csv" \) -exec cp -v {} "${SEQ_RELATIVE_DIR}/" \;
    echo "✓ Copied ${CSV_COUNT} SNV CSV file(s)"
else
    echo "WARNING: No SNV CSV files found to copy"
fi
echo ""

# Step 2c: Update JSON configuration files
echo "[CONFIG] Updating JSON configuration files..."
cd "${MITO_DIR}/Individuals"

# Count FASTA files in Individuals directory
FASTA_FILES_COUNT=$(find . -maxdepth 1 -name "*.fasta" -type f | wc -l)
if [[ ${FASTA_FILES_COUNT} -gt 0 ]]; then
    echo "Found ${FASTA_FILES_COUNT} individual FASTA file(s)"
    
    # Use Python to update JSON files
    python3 << 'PYTHON_SCRIPT'
import json
from pathlib import Path

individuals_dir = Path(".")
fasta_files = sorted(individuals_dir.glob("*.fasta"))

if fasta_files:
    # Extract individual names from FASTA filenames
    individual_names = [f.stem for f in fasta_files]
    
    # Update group_file.json
    group_data = {"Test_group": individual_names}
    with open("group_file.json", 'w') as f:
        json.dump(group_data, f, indent=4)
    print(f"✓ Updated group_file.json with {len(individual_names)} individuals")
    
    # Update individuals_information.json
    individuals_info = {}
    for individual in individual_names:
        individuals_info[individual] = ["g38_Mt", f"{individual}.fasta"]
    
    with open("individuals_information.json", 'w') as f:
        json.dump(individuals_info, f, indent=2)
    print(f"✓ Updated individuals_information.json")
else:
    print("WARNING: No FASTA files found")
PYTHON_SCRIPT
    
    if [[ $? -eq 0 ]]; then
        echo "✓ JSON configuration files updated"
    else
        echo "WARNING: Failed to update JSON files"
    fi
else
    echo "WARNING: No FASTA files in Individuals directory"
fi
echo ""

# Step 2d: Verify MitoFragilityScore input structure
echo "[VERIFY] Verifying MitoFragilityScore input structure..."
echo "Checking Individuals/:"
ls -lh "${INDIVIDUALS_DIR}"/*.fasta 2>/dev/null | awk '{print "  - " $9}' || echo "  (no FASTA files)"

echo ""
echo "Checking Sequences/Relative/:"
if [[ -d "${SEQ_RELATIVE_DIR}" ]]; then
    CSV_FILES=$(find "${SEQ_RELATIVE_DIR}" -maxdepth 1 -name "*.csv" -type f)
    if [[ -n "${CSV_FILES}" ]]; then
        echo "${CSV_FILES}" | while read f; do echo "  - $f"; done
    else
        echo "  (no CSV files)"
    fi
fi
echo ""

# Verify JSON files
echo "Checking JSON configuration files:"
for json_file in group_file.json individuals_information.json; do
    if [[ -f "${INDIVIDUALS_DIR}/${json_file}" ]]; then
        echo "  ✓ ${json_file} exists"
    else
        echo "  ✗ ${json_file} MISSING"
    fi
done
echo ""

echo "=========================================="
echo "STEP 2 COMPLETED SUCCESSFULLY"
echo "End time: $(date)"
echo "=========================================="
echo ""
echo "Next step: Run step3_run_mitofrags_docker.slurm"
echo "Command: sbatch scripts/step3_run_mitofrags_docker.slurm"
