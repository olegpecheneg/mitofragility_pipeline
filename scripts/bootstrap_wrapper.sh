#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${REPO_ROOT}"

DATA_DIR="DataPreparing"
MITO_DIR="MitoFragilityScore"
DATA_URL="https://github.com/olegpecheneg/study"
DATA_BRANCH="refactoring/dataprep-modularization"
MITO_URL="https://github.com/NathanFiorellino/MitoFragilityScore.git"
MITO_BRANCH="main"

if [[ ! -d .git ]]; then
  echo "Initializing root wrapper git repository..."
  git init
fi

cat > .gitmodules <<EOF
[submodule "DataPreparing"]
	path = ${DATA_DIR}
	url = ${DATA_URL}
	branch = ${DATA_BRANCH}

[submodule "MitoFragilityScore"]
	path = ${MITO_DIR}
	url = ${MITO_URL}
	branch = ${MITO_BRANCH}
EOF

git add .gitmodules

git config -f .gitmodules --name-only --get-regexp '^submodule\..*\.url$' >/dev/null 2>&1 || true

echo "Ensuring submodule directories are initialized..."
for path in "${DATA_DIR}" "${MITO_DIR}" ; do
  if [[ ! -d "${path}" ]]; then
    echo "Cloning ${path} from configured repository..."
    if [[ "${path}" == "${DATA_DIR}" ]]; then
      git submodule add -b "${DATA_BRANCH}" "${DATA_URL}" "${path}"
    else
      git submodule add -b "${MITO_BRANCH}" "${MITO_URL}" "${path}"
    fi
  else
    if [[ -d "${path}/.git" || -f "${path}/.git" ]]; then
      echo "Using existing repository at ${path}."
      git submodule init "${path}"
      git add "${path}"
    else
      echo "Error: Existing path ${path} is not a git repository." >&2
      exit 1
    fi
  fi
done

# Initialize or update submodule metadata
git submodule update --init --recursive

if [[ -z "$(git rev-parse --verify HEAD 2>/dev/null || true)" ]]; then
  echo "Creating initial wrapper commit..."
  git add .gitmodules
  git commit -m "Initialize root wrapper repository with DataPreparing and MitoFragilityScore submodules"
else
  echo "Root wrapper repository already has commits. Updating submodule state only."
fi

echo "\nWrapper repository is initialized."
echo "Run 'git submodule status' to verify submodule state."
echo "Then run 'sbatch scripts/orchestrate_pipeline.slurm' to execute the pipeline."
