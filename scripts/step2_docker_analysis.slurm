#!/bin/bash
#SBATCH --job-name=mito_step2  
#SBATCH --output=logs/step2_%j.log
#SBATCH --error=logs/errors_step2_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=32
#SBATCH --mem=100G
#SBATCH --time=12:00:00
#SBATCH --partition=standard

# Exit on any error; fail on undefined variables
set -e
set -u

echo "=== STEP 2: DOCKER ENERGY ANALYSIS ==="
echo "Job ID: ${SLURM_JOB_ID}"
echo "Start time: $(date)"

# Verify Docker is available
echo "Checking Docker availability..."
which docker > /dev/null || { echo "ERROR: Docker not found"; exit 1; }
echo "✓ Docker is available"

# Verify input sequences from Step 1
echo "Verifying Step 1 outputs (sequences)..."
SEQ_DIR="${SLURM_SUBMIT_DIR}/DataPreparing/sequences/relative_seq"
[[ -d "${SEQ_DIR}" ]] || { echo "ERROR: Sequences directory not found: ${SEQ_DIR}"; exit 1; }
SEQ_COUNT=$(ls ${SEQ_DIR}/*.fasta 2>/dev/null | wc -l)
[[ ${SEQ_COUNT} -gt 0 ]] || { echo "ERROR: No FASTA sequences found"; exit 1; }
echo "✓ Found ${SEQ_COUNT} sequences to process"

# Change to docker directory
echo "Starting Docker analysis..."
cd ${SLURM_SUBMIT_DIR}/MitoFragilityScore

# Verify docker-compose file exists
[[ -f "docker-compose.yml" ]] || { echo "ERROR: docker-compose.yml not found"; exit 1; }
echo "✓ docker-compose.yml found"

# Run docker-compose with timeout and error handling
echo "Running: docker-compose up --build"
timeout 11h docker-compose up --build || \
  { echo "ERROR: Docker analysis failed or timed out"; exit 1; }

echo "=== STEP 2 COMPLETED ==="
echo "End time: $(date)"
echo "Note: Check MitoFragilityScore/Fragility and Energies directories for results"