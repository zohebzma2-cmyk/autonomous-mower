#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Build the fabrication ZIP from an explicit list: the quote sheet, and a STEP + drawing for each part on it.
# Usage: cad/package_fabrication.sh NEW_FOLDER   (must not exist yet; PY=python with cadquery, trimesh)
set -euo pipefail
OUT="${1:?usage: package_fabrication.sh NEW_FOLDER}"
mkdir "$OUT"; OUT="$(cd "$OUT" && pwd)"; cd "$(dirname "$0")"
PY="${PY:-python3}"; NAME=autonomous-mower-fabrication
"$PY" ../scripts/fabrication_check.py
"$PY" stl_to_step.py
mkdir -p "$OUT/$NAME/step" "$OUT/$NAME/drawings"
cp FABRICATION.md ../LICENSE "$OUT/$NAME/"
for p in $(grep -oE 'PRINT_[A-Za-z0-9_]+\.step' FABRICATION.md | sed 's/\.step$//' | sort -u); do
  cp "step/$p.step" "$OUT/$NAME/step/"
  cp "drawings/${p}_drawing.pdf" "$OUT/$NAME/drawings/"
done
(cd "$OUT" && zip -qrX9 "$NAME.zip" "$NAME")
ls -l "$OUT/$NAME.zip"
