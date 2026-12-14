#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
for f in DataPreparing/dataprep/exports.py MitoFragilityScore/src/settings.json; do
    test -f "$f" || { echo "Missing $f. Initialize the pinned submodules." >&2; exit 1; }
done
docker build --platform linux/amd64 --tag mitofragility:local .
