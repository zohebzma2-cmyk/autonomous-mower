#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Try ArduPilot steering gains against the simulated machine:  ./sweep.sh rail|level  < gains.txt  (one set per line)
set -uo pipefail
cd "$(dirname "$0")"; PY="${PY:-python3}"; link="$1"; i=10
while IFS= read -r line; do
  args=(); for p in $line; do case $p in --*) args+=("${p%%=*}" "${p#*=}");; *) args+=(--param "$p");; esac; done
  "$PY" ardupilot_mow.py --link "$link" --inst $((i++)) --timeout 150 ${args[@]+"${args[@]}"} 2>&1 | tail -1 &
  (( (i-10) % 5 == 0 )) && wait
done
wait
