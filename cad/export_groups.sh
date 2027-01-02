#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Export the assembly as one coloured mesh per part group, straight from the CAD (mm).
#   ./export_groups.sh OUT_DIR
set -euo pipefail
cd "$(dirname "$0")"; out="$1"; mkdir -p "$out"
G="frame bars body deck_shell deck_parts chute rims tyres_rear tyres_front casters seat controls tank engine accent letters blade
   retro_brain retro_actuators retro_brackets retro_gps retro_lidar retro_camera retro_estop retro_sonar retro_display
   bagger_frame bagger_chute chute_collar bagger_bins bagger_door bagger_pulleys bagger_belt bagger_cover dump_act_body dump_act_rod boom_asm boom_post boom_arm trim_head trim_line sprayer_frame sprayer_tank"
export out
echo $G | tr ' ' '\n' | xargs -P 6 -I{} sh -c 'openscad --backend=manifold -q -D "SHOW=\"{}\"" -o "$out/{}.off" assembly.scad 2>&1 | grep -E "ERROR|Assertion" && exit 255 || true'
openscad -o "$out/dims.csg" mower.scad 2>&1 | sed -n 's/^ECHO: "DIMS \(.*\)"$/\1/p' > "$out/dims.json"
rm -f "$out/dims.csg"; ls "$out" | wc -l
