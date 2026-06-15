#!/bin/bash
#SBATCH --job-name=mito_step1
#SBATCH --output=logs/step1_%j.log
#SBATCH --error=logs/errors_step1_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --partition=standard

# Exit on any error; fail on undefined variables
set -e
set -u

echo "=== STEP 1: DNA SEQUENCE GENERATION ==="
echo "Job ID: ${SLURM_JOB_ID}"
echo "Start time: $(date)"
echo "Using region from settings.json and reference_sequence_information.json"

# Activate virtual environment
echo "Activating Python venv..."
source ${SLURM_SUBMIT_DIR}/venv/bin/activate || { echo "ERROR: venv activation failed"; exit 1; }

# Verify input files exist
echo "Verifying input files..."
[[ -f "${SLURM_SUBMIT_DIR}/DataPreparing/snv_csv/snvs.csv" ]] || { echo "ERROR: SNV CSV file not found"; exit 1; }
echo "✓ SNV CSV file exists"

# Verify Python and required modules
echo "Verifying Python environment..."
python3 -c "import pandas, numpy, Bio" || { echo "ERROR: Required Python modules missing"; exit 1; }
echo "✓ Required modules available"

# Run sequence generation
echo "Generating sequences..."
cd ${SLURM_SUBMIT_DIR}/DataPreparing/script
python3 mt_DNA_builder.py --mode csv --run-id ${SLURM_JOB_ID} \
  --csv-path ${SLURM_SUBMIT_DIR}/DataPreparing/snv_csv/snvs.csv || \
  { echo "ERROR: Sequence generation failed"; exit 1; }

# Verify outputs were generated
echo "Verifying output..."
[[ -d "${SLURM_SUBMIT_DIR}/DataPreparing/sequences/relative_seq" ]] || \
  { echo "ERROR: No sequences directory created"; exit 1; }
SEQ_COUNT=$(ls ${SLURM_SUBMIT_DIR}/DataPreparing/sequences/relative_seq/*.fasta 2>/dev/null | wc -l)
echo "✓ Generated ${SEQ_COUNT} FASTA sequences"

echo "=== STEP 1 COMPLETED ==="
echo "End time: $(date)"