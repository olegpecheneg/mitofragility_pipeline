#!/bin/bash
#SBATCH --job-name=mito_step1
#SBATCH --output=logs/step1_%j.log
#SBATCH --error=logs/errors_step1_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=06:00:00

set -e
set -u

echo "=========================================="
echo "STEP 1: DataPreparing - SNV Generation"
echo "=========================================="
echo "Job ID: ${SLURM_JOB_ID}"
echo "Start time: $(date)"
echo ""

# Set directories relative to script location
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname "${SCRIPT_DIR}")"
DATAPREP_DIR="${REPO_ROOT}/DataPreparing"
LOGS_DIR="${REPO_ROOT}/logs"

# Verify directories exist
echo "[CHECK] Verifying directory structure..."
for dir in "${DATAPREP_DIR}" "${LOGS_DIR}"; do
    [[ -d "${dir}" ]] || { echo "ERROR: Directory not found: ${dir}"; exit 1; }
done
echo "✓ Directory structure verified"
echo ""

# Check for Python
echo "[CHECK] Verifying Python environment..."
which python3 > /dev/null || { echo "ERROR: Python3 not found"; exit 1; }
PYTHON_VERSION=$(python3 --version)
echo "✓ Found: ${PYTHON_VERSION}"
echo ""

# Create virtual environment if not exists
echo "[SETUP] Checking Python virtual environment..."
VENV_DIR="${DATAPREP_DIR}/.venv"
if [[ ! -d "${VENV_DIR}" ]]; then
    echo "Creating virtual environment at ${VENV_DIR}..."
    python3 -m venv "${VENV_DIR}"
    echo "✓ Virtual environment created"
fi
echo ""

# Activate virtual environment
echo "[SETUP] Activating virtual environment..."
source "${VENV_DIR}/bin/activate"
echo "✓ Virtual environment activated"
echo "Python: $(python --version)"
echo "pip: $(pip --version)"
echo ""

# Install/verify dependencies
echo "[SETUP] Installing dependencies..."
cd "${DATAPREP_DIR}"
if [[ -f requirements.txt ]]; then
    pip install --quiet --upgrade pip
    pip install --quiet -r requirements.txt
    echo "✓ Dependencies installed"
else
    echo "WARNING: requirements.txt not found"
fi
echo ""

# Verify input data exists
echo "[INPUT] Verifying input data..."
INPUT_FASTA_DIR="${DATAPREP_DIR}/fastas"
if [[ ! -d "${INPUT_FASTA_DIR}" ]]; then
    echo "ERROR: FASTA directory not found: ${INPUT_FASTA_DIR}"
    echo "Please ensure input FASTA files are in: ${INPUT_FASTA_DIR}"
    exit 1
fi

FASTA_COUNT=$(find "${INPUT_FASTA_DIR}" -maxdepth 1 -name "*.fasta" -type f | wc -l)
if [[ ${FASTA_COUNT} -eq 0 ]]; then
    echo "ERROR: No FASTA files found in ${INPUT_FASTA_DIR}"
    exit 1
fi
echo "✓ Found ${FASTA_COUNT} FASTA file(s)"
echo ""

# Run DataPreparing pipeline
echo "[EXECUTE] Running DataPreparing pipeline..."
echo "Command: python run_pipeline.py"
echo "Output will be saved to: output/"
echo ""

if python run_pipeline.py; then
    echo ""
    echo "[SUCCESS] SNV generation completed successfully"
    
    # Check for output files
    echo ""
    echo "[OUTPUT] Verifying generated files..."
    OUTPUT_DIR="${DATAPREP_DIR}/output"
    if [[ -d "${OUTPUT_DIR}" ]]; then
        FILE_COUNT=$(find "${OUTPUT_DIR}" -type f | wc -l)
        echo "✓ Generated ${FILE_COUNT} output file(s)"
    fi
else
    echo ""
    echo "[ERROR] SNV generation failed"
    exit 1
fi

echo ""
echo "=========================================="
echo "STEP 1 COMPLETED SUCCESSFULLY"
echo "End time: $(date)"
echo "=========================================="
echo ""
echo "Next step: Run step2_prepare_mitofrags_input.slurm"
echo "Command: sbatch scripts/step2_prepare_mitofrags_input.slurm"
