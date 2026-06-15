#!/bin/bash
#SBATCH --job-name=mito_step3
#SBATCH --output=logs/step3_%j.log  
#SBATCH --error=logs/errors_step3_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --partition=standard

# Exit on any error; fail on undefined variables
set -e
set -u

echo "=== STEP 3: VISUALIZATION & ARCHIVING ==="
echo "Job ID: ${SLURM_JOB_ID}"
echo "Start time: $(date)"

# Activate virtual environment
echo "Activating Python venv..."
source ${SLURM_SUBMIT_DIR}/venv/bin/activate || { echo "ERROR: venv activation failed"; exit 1; }

# Verify Step 2 outputs exist
echo "Verifying Step 2 outputs..."
[[ -d "${SLURM_SUBMIT_DIR}/MitoFragilityScore/Fragility" ]] || \
  { echo "ERROR: Fragility directory not found; did Step 2 complete successfully?"; exit 1; }
echo "✓ Fragility directory found"

# Generate visualizations
echo "Generating scatter plots with n_std analysis..."
cd ${SLURM_SUBMIT_DIR}/DataPreparing/script
python3 scatter_plus_n_std.py || \
  { echo "ERROR: Visualization failed"; exit 1; }
echo "✓ Visualization completed"

# Archive results
echo "Archiving results..."
cd ${SLURM_SUBMIT_DIR}

# Verify directories to archive exist
echo "Verifying result directories..."
[[ -d "DataPreparing/output" ]] && echo "✓ DataPreparing/output exists" || echo "⚠ DataPreparing/output not found"
[[ -d "MitoFragilityScore/Fragility" ]] && echo "✓ MitoFragilityScore/Fragility exists" || echo "⚠ MitoFragilityScore/Fragility not found"
[[ -d "MitoFragilityScore/Energies" ]] && echo "✓ MitoFragilityScore/Energies exists" || echo "⚠ MitoFragilityScore/Energies not found"

# Create archive (use --ignore-failed-read to handle missing dirs)
echo "Creating tar.gz archive..."
tar --ignore-failed-read -czf results_${SLURM_JOB_ID}.tar.gz \
  DataPreparing/output/ \
  MitoFragilityScore/Fragility/ \
  MitoFragilityScore/Energies/ \
  DataPreparing/visualization.log \
  DataPreparing/errors.log 2>/dev/null || \
  { echo "ERROR: Archive creation failed"; exit 1; }

# Verify archive was created
[[ -f "results_${SLURM_JOB_ID}.tar.gz" ]] || { echo "ERROR: Archive file not created"; exit 1; }
ARCHIVE_SIZE=$(du -h results_${SLURM_JOB_ID}.tar.gz | cut -f1)
echo "✓ Archive created: results_${SLURM_JOB_ID}.tar.gz (${ARCHIVE_SIZE})"

# Create checksum for archive integrity verification
echo "Generating SHA256 checksum..."
sha256sum results_${SLURM_JOB_ID}.tar.gz > results_${SLURM_JOB_ID}.tar.gz.sha256
echo "✓ Checksum saved to results_${SLURM_JOB_ID}.tar.gz.sha256"

echo ""
echo "=== STEP 3 COMPLETED ==="
echo "End time: $(date)"
echo ""
echo "Results Summary:"
echo "  Archive: results_${SLURM_JOB_ID}.tar.gz (${ARCHIVE_SIZE})"
echo "  Checksum: results_${SLURM_JOB_ID}.tar.gz.sha256"
echo ""
echo "To download results:"
echo "  scp -P 57825 user@minerva:~/projects/MitoFragility/results_${SLURM_JOB_ID}.tar.gz* ./"
echo ""
echo "To verify archive integrity:"
echo "  sha256sum -c results_${SLURM_JOB_ID}.tar.gz.sha256"
echo ""
echo "To extract:"
echo "  tar -xzf results_${SLURM_JOB_ID}.tar.gz"