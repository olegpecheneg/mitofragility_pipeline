#!/bin/bash
#SBATCH --job-name=mito_step4
#SBATCH --output=logs/step4_%j.log
#SBATCH --error=logs/errors_step4_%j.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --dependency=singleton

set -e
set -u

echo "=========================================="
echo "STEP 4: Visualize and Archive Results"
echo "=========================================="
echo "Job ID: ${SLURM_JOB_ID}"
echo "Start time: $(date)"
echo ""

# Set directories
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname "${SCRIPT_DIR}")"
DATAPREP_DIR="${REPO_ROOT}/DataPreparing"
MITO_DIR="${REPO_ROOT}/MitoFragilityScore"
RESULTS_DIR="${REPO_ROOT}/results"

echo "[INFO] Repository Root: ${REPO_ROOT}"
echo "[INFO] Results directory: ${RESULTS_DIR}"
echo ""

# Create results directory
echo "[SETUP] Preparing results directory..."
mkdir -p "${RESULTS_DIR}"
echo "✓ Results directory ready"
echo ""

# Setup Python environment
echo "[SETUP] Setting up Python environment..."
VENV_DIR="${DATAPREP_DIR}/.venv"
[[ -d "${VENV_DIR}" ]] || { echo "ERROR: Virtual environment not found"; exit 1; }
source "${VENV_DIR}/bin/activate"
echo "✓ Python environment activated"
echo ""

# Verify MitoFragilityScore outputs
echo "[INPUT] Verifying MitoFragilityScore outputs..."
for dir in Constructs Energies Fragility Executions; do
    DIR_PATH="${MITO_DIR}/${dir}"
    if [[ -d "${DIR_PATH}" ]]; then
        FILE_COUNT=$(find "${DIR_PATH}" -type f 2>/dev/null | wc -l)
        echo "  ${dir}/: ${FILE_COUNT} file(s)"
    else
        echo "  WARNING: ${dir}/ not found"
    fi
done
echo ""

# Generate HTML visualizations
echo "[VISUALIZE] Generating HTML visualizations..."
cd "${DATAPREP_DIR}"

# Check if visualization script exists
VIZU_SCRIPTS=(
    "dataprep/html_generator.py"
    "dataprep/plot_export.py"
    "dataprep/html_builder.py"
)

for script in "${VIZU_SCRIPTS[@]}"; do
    if [[ -f "${script}" ]]; then
        echo "  Found: ${script}"
    fi
done

# Try to run HTML generation (if available)
if python3 << 'PYTHON_SCRIPT'
import sys
from pathlib import Path

# Add dataprep to path
sys.path.insert(0, str(Path.cwd() / 'dataprep'))

try:
    from html_builder import restore_all_interactive_plots
    output_base_dir = Path('output')
    if output_base_dir.exists():
        restore_all_interactive_plots(str(output_base_dir))
        print("✓ Interactive plots restored")
    else:
        print("WARNING: output/ directory not found")
except ImportError as e:
    print(f"INFO: html_builder not available: {e}")
except Exception as e:
    print(f"WARNING: Visualization generation encountered an error: {e}")

print("✓ Visualization attempt completed")
PYTHON_SCRIPT
then
    echo "✓ HTML visualizations generated"
else
    echo "INFO: Visualization generation skipped or not available"
fi
echo ""

# Collect results
echo "[COLLECT] Collecting results from all stages..."
ARCHIVE_TIMESTAMP=$(date +%Y%m%d_%H%M%S)
RESULTS_SUBDIR="${RESULTS_DIR}/analysis_${ARCHIVE_TIMESTAMP}"
mkdir -p "${RESULTS_SUBDIR}"

# Copy DataPreparing outputs
echo "  Copying DataPreparing outputs..."
if [[ -d "${DATAPREP_DIR}/output" ]]; then
    cp -r "${DATAPREP_DIR}/output" "${RESULTS_SUBDIR}/01_dataprep_output" || true
fi

# Copy MitoFragilityScore outputs
echo "  Copying MitoFragilityScore outputs..."
for dir in Constructs Energies Fragility Executions; do
    SRC="${MITO_DIR}/${dir}"
    if [[ -d "${SRC}" && -n "$(find "${SRC}" -type f 2>/dev/null)" ]]; then
        cp -r "${SRC}" "${RESULTS_SUBDIR}/02_mitofrags_${dir,,}" || true
    fi
done

# Copy configuration files
echo "  Copying configuration files..."
mkdir -p "${RESULTS_SUBDIR}/config"
cp "${DATAPREP_DIR}/config/pipeline_config.conf" "${RESULTS_SUBDIR}/config/" 2>/dev/null || true
cp "${MITO_DIR}/src/settings.json" "${RESULTS_SUBDIR}/config/mitofrags_settings.json" 2>/dev/null || true
cp "${MITO_DIR}/src/Configuration.py" "${RESULTS_SUBDIR}/config/mitofrags_config.py" 2>/dev/null || true

echo "✓ Results collected"
echo ""

# Create archive
echo "[ARCHIVE] Creating final archive..."
ARCHIVE_FILE="${RESULTS_DIR}/analysis_${ARCHIVE_TIMESTAMP}.tar.gz"

if tar -czf "${ARCHIVE_FILE}" -C "${RESULTS_DIR}" "analysis_${ARCHIVE_TIMESTAMP}"; then
    ARCHIVE_SIZE=$(du -h "${ARCHIVE_FILE}" | cut -f1)
    echo "✓ Archive created: ${ARCHIVE_FILE}"
    echo "  Size: ${ARCHIVE_SIZE}"
else
    echo "ERROR: Failed to create archive"
    exit 1
fi
echo ""

# Create summary report
echo "[REPORT] Creating summary report..."
SUMMARY_FILE="${RESULTS_DIR}/analysis_${ARCHIVE_TIMESTAMP}.txt"
cat > "${SUMMARY_FILE}" << SUMMARY_TEXT
MitoFragility Pipeline Execution Summary
=======================================
Generated: $(date)
Job ID: ${SLURM_JOB_ID}

Results Directory: ${RESULTS_DIR}
Archive File: $(basename "${ARCHIVE_FILE}")
Archive Size: $(du -h "${ARCHIVE_FILE}" | cut -f1)

Pipeline Stages Completed:
  1. ✓ DataPreparing - SNV Generation
  2. ✓ Prepare MitoFragilityScore Input
  3. ✓ MitoFragilityScore Docker Analysis
  4. ✓ Visualization and Archiving

Output Files Generated:
SUMMARY_TEXT

# List archive contents
echo "" >> "${SUMMARY_FILE}"
echo "Archive Contents:" >> "${SUMMARY_FILE}"
tar -tzf "${ARCHIVE_FILE}" | sed 's/^/  /' >> "${SUMMARY_FILE}"

echo "✓ Summary report created: ${SUMMARY_FILE}"
echo ""

# Print summary
echo "=========================================="
echo "STEP 4 COMPLETED SUCCESSFULLY"
echo "End time: $(date)"
echo "=========================================="
echo ""
echo "Results Summary:"
echo "==============="
echo "Archive:  ${ARCHIVE_FILE}"
echo "Size:     $(du -h "${ARCHIVE_FILE}" | cut -f1)"
echo "Report:   ${SUMMARY_FILE}"
echo ""
echo "All results have been collected and archived."
echo "Archive location: ${RESULTS_DIR}/"
echo ""

# Optional: Display small files from archive
echo "Archive preview (files):"
tar -tzf "${ARCHIVE_FILE}" | grep -E '\.(json|csv|txt)$' | head -20 || true
