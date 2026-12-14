#!/usr/bin/env bash
#SBATCH --job-name=mitofragility
#SBATCH --output=mitofragility-%j.log
#SBATCH --cpus-per-task=32
#SBATCH --mem=128G
#SBATCH --time=24:00:00
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?Submit from the project directory}"
if [[ -z "${MITO_SIF:-}" ]]; then
    exec .venv/bin/python pipeline.py "$@"
fi
test -r "$MITO_SIF" || { echo "Cannot read $MITO_SIF" >&2; exit 1; }
runtime=$(command -v apptainer || command -v singularity)
inputs=$(realpath -e "${MITO_INPUT:?Set MITO_INPUT to the FASTA directory}")
mkdir -p results
exec "$runtime" exec --cleanenv --pwd /app \
    --bind "$inputs:/input:ro" --bind "$PWD/results:/output" "$MITO_SIF" \
    python /app/pipeline.py --input /input --output /output "$@"
