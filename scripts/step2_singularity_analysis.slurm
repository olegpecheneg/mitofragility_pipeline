#!/bin/bash
#SBATCH --job-name=mito_step2  
#SBATCH --output=logs/step2_%j.log
#SBATCH --error=logs/errors_step2_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=32
#SBATCH --mem=100G
#SBATCH --time=24:00:00

set -e
set -u

echo "=== STEP 2: SINGULARITY ENERGY ANALYSIS ==="
echo "Job ID: ${SLURM_JOB_ID}"
echo "Start time: $(date)"

# Verify Singularity is available
echo "Checking Singularity availability..."
which singularity > /dev/null || { echo "ERROR: Singularity not found"; exit 1; }
echo "✓ Singularity is available: $(singularity --version)"

# Verify Step 1 outputs
echo "Verifying Step 1 outputs..."
SEQ_DIR="${SLURM_SUBMIT_DIR}/MitoFragilityScore/Individuals"
[[ -d "${SEQ_DIR}" ]] || { echo "ERROR: Sequences directory not found: ${SEQ_DIR}"; exit 1; }
SEQ_COUNT=$(ls ${SEQ_DIR}/*.fasta 2>/dev/null | wc -l)
[[ ${SEQ_COUNT} -gt 0 ]] || { echo "ERROR: No FASTA sequences found"; exit 1; }
echo "✓ Found ${SEQ_COUNT} sequences to process"

# Verify JSON configuration
echo "Verifying JSON configuration..."
[[ -f "${SLURM_SUBMIT_DIR}/MitoFragilityScore/Individuals/group_file.json" ]] || { echo "ERROR: group_file.json not found"; exit 1; }
[[ -f "${SLURM_SUBMIT_DIR}/MitoFragilityScore/Individuals/individuals_information.json" ]] || { echo "ERROR: individuals_information.json not found"; exit 1; }
echo "✓ JSON configuration files found"

# Build Singularity image if not exists
SIF_IMAGE="${SLURM_SUBMIT_DIR}/MitoFragilityScore/mitofragility.sif"
DEF_FILE="${SLURM_SUBMIT_DIR}/MitoFragilityScore/singularity.def"

echo "Building Singularity image..."
cd ${SLURM_SUBMIT_DIR}/MitoFragilityScore

if [[ ! -f "${SIF_IMAGE}" ]]; then
    singularity build --fakeroot "${SIF_IMAGE}" "${DEF_FILE}" || {
        echo "ERROR: Failed to build Singularity image"
        exit 1
    }
    echo "✓ Singularity image built"
else
    echo "✓ Singularity image already exists"
fi

# Run analysis with Singularity
echo "Starting Singularity analysis..."
singularity run \
    --bind "${SLURM_SUBMIT_DIR}/MitoFragilityScore/src:/src" \
    --bind "${SLURM_SUBMIT_DIR}/MitoFragilityScore/Constructs:/Constructs" \
    --bind "${SLURM_SUBMIT_DIR}/MitoFragilityScore/Energies:/Energies" \
    --bind "${SLURM_SUBMIT_DIR}/MitoFragilityScore/Executions:/Executions" \
    --bind "${SLURM_SUBMIT_DIR}/MitoFragilityScore/Fragility:/Fragility" \
    --bind "${SLURM_SUBMIT_DIR}/MitoFragilityScore/Individuals:/Individuals" \
    --bind "${SLURM_SUBMIT_DIR}/MitoFragilityScore/Sequences:/Sequences" \
    "${SIF_IMAGE}" || {
        echo "ERROR: Singularity analysis failed"
        exit 1
    }

echo "=== STEP 2 COMPLETED ==="
echo "End time: $(date)"
echo "Note: Check MitoFragilityScore/Fragility and Energies directories for results"
