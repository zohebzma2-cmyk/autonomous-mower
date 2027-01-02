#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# The animated 3D model for the web, straight from the CAD:   ./export_glb.sh [assembly.glb]
# Needs openscad and a python with trimesh, fast-simplification and pygltflib (../scripts/setup-dev.sh; or PY=...).
set -euo pipefail
cd "$(dirname "$0")"; out="${1:-assembly.glb}"; case "$out" in /*) ;; *) out="$OLDPWD/$out";; esac
PY="${PY:-../.venv/bin/python}"; [ -x "$PY" ] || PY=python3
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT; export t
echo accent bagger_belt bagger_bins bagger_chute bagger_cover bagger_door bagger_frame bagger_pulleys black_a black_b blade body boom_asm \
     chute_collar chute deck dump_act_body dump_act_rod letters retro_actuators retro_brackets retro_brain retro_camera retro_display \
     retro_estop retro_gps retro_lidar retro_sonar rims sprayer_frame sprayer_tank | tr ' ' '\n' |
  xargs -P 6 -I{} sh -c 'openscad --backend=manifold -q -D "SHOW=\"{}\"" -o "$t/assembly_{}.stl" assembly.scad 2>/dev/null || echo "empty: {}"'
"$PY" build_glb.py "$t" "$out"
