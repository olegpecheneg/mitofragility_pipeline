#!/bin/bash
#SBATCH --job-name=mito_step3
#SBATCH --output=logs/step3_%j.log
#SBATCH --error=logs/errors_step3_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=18
#SBATCH --mem=96G
#SBATCH --time=12:00:00
#SBATCH --dependency=singleton

set -e
set -u

echo "=========================================="
echo "STEP 3: Run MitoFragilityScore Docker"
echo "=========================================="
echo "Job ID: ${SLURM_JOB_ID}"
echo "Start time: $(date)"
echo "CPUs allocated: ${SLURM_CPUS_PER_TASK}"
echo "Memory allocated: ${SLURM_MEM} MB"
echo ""

# Set directories
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname "${SCRIPT_DIR}")"
MITO_DIR="${REPO_ROOT}/MitoFragilityScore"

echo "[INFO] Repository Root: ${REPO_ROOT}"
echo "[INFO] MitoFragilityScore: ${MITO_DIR}"
echo ""

# Verify MitoFragilityScore directory
echo "[CHECK] Verifying MitoFragilityScore directory..."
[[ -d "${MITO_DIR}" ]] || { echo "ERROR: MitoFragilityScore directory not found"; exit 1; }
echo "✓ MitoFragilityScore directory exists"
echo ""

# Check for Docker
echo "[CHECK] Verifying Docker..."
which docker > /dev/null || { echo "ERROR: Docker not found"; exit 1; }
DOCKER_VERSION=$(docker --version)
echo "✓ Found: ${DOCKER_VERSION}"
echo ""

# Verify input files
echo "[INPUT] Verifying MitoFragilityScore input files..."
INDIVIDUALS_DIR="${MITO_DIR}/Individuals"
SEQUENCES_DIR="${MITO_DIR}/Sequences"

# Check FASTA files
FASTA_COUNT=$(find "${INDIVIDUALS_DIR}" -maxdepth 1 -name "*.fasta" -type f | wc -l)
echo "FASTA files: ${FASTA_COUNT}"
if [[ ${FASTA_COUNT} -eq 0 ]]; then
    echo "ERROR: No FASTA files found in Individuals/"
    echo "Please run: sbatch scripts/step2_prepare_mitofrags_input.slurm"
    exit 1
fi

# Check JSON configuration
for json_file in group_file.json individuals_information.json; do
    if [[ ! -f "${INDIVIDUALS_DIR}/${json_file}" ]]; then
        echo "ERROR: ${json_file} not found in Individuals/"
        exit 1
    fi
done
echo "✓ JSON configuration files verified"
echo ""

# Verify reference sequences
echo "[CHECK] Verifying reference sequences..."
REF_DIR="${SEQUENCES_DIR}/Reference"
if [[ ! -d "${REF_DIR}" ]]; then
    echo "ERROR: Reference sequence directory not found"
    exit 1
fi

REF_COUNT=$(find "${REF_DIR}" -name "*.fasta" -type f | wc -l)
echo "Reference sequence files: ${REF_COUNT}"
if [[ ${REF_COUNT} -eq 0 ]]; then
    echo "WARNING: No reference sequences found (this may be expected)"
fi
echo ""

# Build Docker image if needed
echo "[DOCKER] Checking Docker image..."
IMAGE_NAME="mitofrags:latest"
cd "${MITO_DIR}"

if [[ -f Dockerfile ]]; then
    echo "Building Docker image: ${IMAGE_NAME}"
    if docker build -t "${IMAGE_NAME}" .; then
        echo "✓ Docker image built successfully"
    else
        echo "ERROR: Failed to build Docker image"
        exit 1
    fi
else
    echo "ERROR: Dockerfile not found in ${MITO_DIR}"
    exit 1
fi
echo ""

# Prepare output directories
echo "[PREPARE] Preparing output directories..."
mkdir -p "${MITO_DIR}/Constructs"
mkdir -p "${MITO_DIR}/Energies"
mkdir -p "${MITO_DIR}/Fragility"
mkdir -p "${MITO_DIR}/Executions"
echo "✓ Output directories created"
echo ""

# Run Docker container
echo "[EXECUTE] Running Docker container..."
echo "Command: docker run --rm ..."
echo ""

# Mount volumes for Docker
docker run --rm \
    -v "${MITO_DIR}/src:/src" \
    -v "${MITO_DIR}/Individuals:/Individuals" \
    -v "${MITO_DIR}/Sequences:/Sequences" \
    -v "${MITO_DIR}/Constructs:/Constructs" \
    -v "${MITO_DIR}/Energies:/Energies" \
    -v "${MITO_DIR}/Fragility:/Fragility" \
    -v "${MITO_DIR}/Executions:/Executions" \
    -e NCPUS="${SLURM_CPUS_PER_TASK}" \
    "${IMAGE_NAME}" || {
        echo ""
        echo "[ERROR] Docker container execution failed"
        exit 1
    }

echo ""
echo "[SUCCESS] Docker container execution completed"
echo ""

# Verify output
echo "[OUTPUT] Verifying generated results..."
for dir in Constructs Energies Fragility Executions; do
    DIR_PATH="${MITO_DIR}/${dir}"
    FILE_COUNT=$(find "${DIR_PATH}" -type f 2>/dev/null | wc -l)
    echo "  ${dir}/: ${FILE_COUNT} file(s)"
done
echo ""

echo "=========================================="
echo "STEP 3 COMPLETED SUCCESSFULLY"
echo "End time: $(date)"
echo "=========================================="
echo ""
echo "Next step: Run step4_visualize_and_archive.slurm"
echo "Command: sbatch scripts/step4_visualize_and_archive.slurm"
