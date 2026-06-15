#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MITO_DIR="${REPO_ROOT}/MitoFragilityScore"
DEFAULT_REPO_URL="https://github.com/NathanFiorellino/MitoFragilityScore.git"
BRANCH="main"
REF_SEQ_FILE=""

usage() {
  cat <<EOF
Usage: $(basename "$0") [OPTIONS]

Options:
  --repo-url URL, -r URL      Clone URL for MitoFragilityScore
  --branch BRANCH, -b BRANCH  Branch to checkout (default: main)
  --ref-info FILE, -f FILE    Copy custom reference_sequence_information.json into MitoFragilityScore/Sequences/
  --help, -h                  Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --repo-url|-r)
      shift
      REPO_URL="${1:-}"
      ;;
    --branch|-b)
      shift
      BRANCH="${1:-main}"
      ;;
    --ref-info|-f)
      shift
      REF_SEQ_FILE="${1:-}"
      ;;
    --help|-h)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1"
      usage
      exit 1
      ;;
  esac
  shift
done

REPO_URL="${REPO_URL:-${DEFAULT_REPO_URL}}"

mkdir -p "${REPO_ROOT}"

if [[ -d "${MITO_DIR}" ]]; then
  if [[ -d "${MITO_DIR}/.git" ]]; then
    echo "MitoFragilityScore already exists at ${MITO_DIR}."
    echo "Checking repo status..."
    pushd "${MITO_DIR}" >/dev/null
    git remote -v | sed -n '1p'
    git rev-parse --abbrev-ref HEAD
    if [[ "$(git rev-parse --abbrev-ref HEAD)" != "${BRANCH}" ]]; then
      echo "Warning: current branch is $(git rev-parse --abbrev-ref HEAD), not ${BRANCH}."
    fi
    popd >/dev/null
  else
    echo "Directory exists but is not a git repository: ${MITO_DIR}"
    echo "Remove or rename this directory and rerun the script."
    exit 1
  fi
else
  echo "Cloning MitoFragilityScore from ${REPO_URL} (branch: ${BRANCH})..."
  git clone --branch "${BRANCH}" "${REPO_URL}" "${MITO_DIR}"
fi

if [[ -n "${REF_SEQ_FILE}" ]]; then
  if [[ -f "${REF_SEQ_FILE}" ]]; then
    mkdir -p "${MITO_DIR}/Sequences"
    cp "${REF_SEQ_FILE}" "${MITO_DIR}/Sequences/reference_sequence_information.json"
    echo "Copied reference sequence information to ${MITO_DIR}/Sequences/reference_sequence_information.json"
  else
    echo "ERROR: reference file not found: ${REF_SEQ_FILE}"
    exit 1
  fi
fi

echo "Bootstrap complete."
if [[ -d "${MITO_DIR}" ]]; then
  echo "MitoFragilityScore directory is ready: ${MITO_DIR}"
  echo "Run sbatch scripts/orchestrate_pipeline.slurm after verifying inputs."
fi
