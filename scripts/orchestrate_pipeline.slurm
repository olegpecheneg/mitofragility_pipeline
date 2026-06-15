#!/bin/bash
#SBATCH --job-name=mito_pipeline_orchestrator
#SBATCH --output=logs/orchestrator_%j.log
#SBATCH --error=logs/orchestrator_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:30:00

set -e
set -u

###############################################################################
# MitoFragility Pipeline Orchestrator
# This script coordinates the execution of all pipeline stages
# 
# Usage:
#   sbatch orchestrate_pipeline.slurm
#
# The orchestrator will:
#   1. Validate the environment and input data
#   2. Submit each pipeline stage as a separate SLURM job
#   3. Track execution progress
#   4. Provide status updates
###############################################################################

echo "╔════════════════════════════════════════════════════════════════╗"
echo "║        MitoFragility Pipeline Orchestrator                    ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""
echo "Started: $(date)"
echo "Job ID: ${SLURM_JOB_ID}"
echo ""

# Set directories
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname "${SCRIPT_DIR}")"
LOGS_DIR="${REPO_ROOT}/logs"

echo "Repository: ${REPO_ROOT}"
echo "Scripts: ${SCRIPT_DIR}"
echo "Logs: ${LOGS_DIR}"
echo ""

# Create logs directory if not exists
mkdir -p "${LOGS_DIR}"

###############################################################################
# ENVIRONMENT VALIDATION
###############################################################################

echo "┌─ Validating Environment ─────────────────────────────────────┐"
echo ""

# Check required files
echo "Checking required directories and files..."
required_files=(
    "${SCRIPT_DIR}/step1_dataprep_snv_generation.slurm"
    "${SCRIPT_DIR}/step2_prepare_mitofrags_input.slurm"
    "${SCRIPT_DIR}/step3_run_mitofrags_docker.slurm"
    "${SCRIPT_DIR}/step4_visualize_and_archive.slurm"
    "${REPO_ROOT}/DataPreparing/run_pipeline.py"
    "${REPO_ROOT}/MitoFragilityScore/Dockerfile"
)

for file in "${required_files[@]}"; do
    if [[ -f "${file}" ]]; then
        echo "  ✓ $(basename ${file})"
    else
        echo "  ❌ MISSING: ${file}"
        exit 1
    fi
done
echo ""

# Check for input data
echo "Checking input data..."
DATAPREP_FASTAS="${REPO_ROOT}/DataPreparing/fastas"
FASTA_COUNT=$(find "${DATAPREP_FASTAS}" -maxdepth 1 -name "*.fasta" -type f 2>/dev/null | wc -l)

if [[ ${FASTA_COUNT} -gt 0 ]]; then
    echo "  ✓ Found ${FASTA_COUNT} FASTA file(s) in DataPreparing/fastas/"
else
    echo "  ⚠ WARNING: No FASTA files found in DataPreparing/fastas/"
    echo "      Please add input FASTA files before running the pipeline"
fi
echo ""

# Check for Docker
echo "Checking Docker availability..."
if command -v docker &> /dev/null; then
    echo "  ✓ Docker is available: $(docker --version)"
else
    echo "  ⚠ WARNING: Docker not found (Step 3 will fail)"
fi
echo ""

# Check for Python
echo "Checking Python availability..."
if command -v python3 &> /dev/null; then
    echo "  ✓ Python is available: $(python3 --version)"
else
    echo "  ❌ ERROR: Python3 not found"
    exit 1
fi
echo ""

echo "└─ Environment validation complete ────────────────────────────┘"
echo ""

###############################################################################
# JOB SUBMISSION
###############################################################################

echo "┌─ Submitting Pipeline Jobs ────────────────────────────────────┐"
echo ""

# Step 1: DataPreparing SNV Generation
echo "Submitting STEP 1: DataPreparing SNV Generation..."
STEP1_JOBID=$(sbatch --parsable "${SCRIPT_DIR}/step1_dataprep_snv_generation.slurm")
echo "  Job ID: ${STEP1_JOBID}"
echo ""

# Step 2: Prepare MitoFragilityScore Input (depends on Step 1)
echo "Submitting STEP 2: Prepare MitoFragilityScore Input..."
STEP2_JOBID=$(sbatch --parsable --dependency=afterok:${STEP1_JOBID} "${SCRIPT_DIR}/step2_prepare_mitofrags_input.slurm")
echo "  Job ID: ${STEP2_JOBID}"
echo "  Depends on: Step 1 (${STEP1_JOBID})"
echo ""

# Step 3: Run MitoFragilityScore Docker (depends on Step 2)
echo "Submitting STEP 3: Run MitoFragilityScore Docker..."
STEP3_JOBID=$(sbatch --parsable --dependency=afterok:${STEP2_JOBID} "${SCRIPT_DIR}/step3_run_mitofrags_docker.slurm")
echo "  Job ID: ${STEP3_JOBID}"
echo "  Depends on: Step 2 (${STEP2_JOBID})"
echo ""

# Step 4: Visualization and Archiving (depends on Step 3)
echo "Submitting STEP 4: Visualization and Archiving..."
STEP4_JOBID=$(sbatch --parsable --dependency=afterok:${STEP3_JOBID} "${SCRIPT_DIR}/step4_visualize_and_archive.slurm")
echo "  Job ID: ${STEP4_JOBID}"
echo "  Depends on: Step 3 (${STEP3_JOBID})"
echo ""

echo "└─ All jobs submitted ─────────────────────────────────────────┘"
echo ""

###############################################################################
# EXECUTION SUMMARY
###############################################################################

echo "┌─ Pipeline Execution Summary ──────────────────────────────────┐"
echo ""

# Create a job tracking file
TRACKING_FILE="${LOGS_DIR}/job_tracking_${SLURM_JOB_ID}.txt"
{
    echo "MitoFragility Pipeline Orchestration - Job Tracking"
    echo "Started: $(date)"
    echo "Orchestrator Job ID: ${SLURM_JOB_ID}"
    echo ""
    echo "Submitted Jobs (Execution Order):"
    echo "  1. Step 1: ${STEP1_JOBID} - DataPreparing SNV Generation"
    echo "  2. Step 2: ${STEP2_JOBID} - Prepare MitoFragilityScore Input"
    echo "  3. Step 3: ${STEP3_JOBID} - Run MitoFragilityScore Docker"
    echo "  4. Step 4: ${STEP4_JOBID} - Visualization and Archiving"
} > "${TRACKING_FILE}"

echo "Job Execution Chain:"
echo "  Step 1 (${STEP1_JOBID})"
echo "    ↓"
echo "  Step 2 (${STEP2_JOBID})"
echo "    ↓"
echo "  Step 3 (${STEP3_JOBID})"
echo "    ↓"
echo "  Step 4 (${STEP4_JOBID})"
echo ""
echo "Total Expected Duration: ~21 hours"
echo ""

echo "Tracking file: ${TRACKING_FILE}"
echo ""

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Monitor Pipeline Progress"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "View all pipeline jobs:"
echo "  squeue -j ${STEP1_JOBID},${STEP2_JOBID},${STEP3_JOBID},${STEP4_JOBID}"
echo ""
echo "View logs in real-time:"
echo "  tail -f ${LOGS_DIR}/*"
echo ""
echo "Check specific stage:"
echo "  tail -f ${LOGS_DIR}/step1_*.log"
echo "  tail -f ${LOGS_DIR}/step2_*.log"
echo "  tail -f ${LOGS_DIR}/step3_*.log"
echo "  tail -f ${LOGS_DIR}/step4_*.log"
echo ""

echo "└─ Orchestrator Complete ──────────────────────────────────────┘"
echo ""
echo "Pipeline execution orchestrated successfully!"
echo "End time: $(date)"
echo ""
echo "📋 Next Steps:"
echo "   1. Monitor job progress: squeue"
echo "   2. View logs: tail -f ${LOGS_DIR}/*.log"
echo "   3. Results will be available in: ${REPO_ROOT}/results/"
echo ""