#!/usr/bin/env bash
# v12 (2026-11-11): two-stage start, stage 2. Stage 1 = full year with all PIN0 binaries fixed (HP/TES free),
# solved 0.03 % in ~10 min (seedtest2_fixbin.out) -> its dump is a COMPLETE, design-consistent solution.
# Stage 2 = the real C1-design solve warm-started from that dump. Only start acceptance matters; 30 min.
set -uo pipefail
cd "$(dirname "$0")/../../.."
env PYTHONIOENCODING=utf-8 CALION_MIPGAP=0.0005 CALION_TIMELIMIT=1800 CALION_MIPFOCUS=3 CALION_NO_SOLFILES=1 \
  CALION_OUT_BASE=output/v12/_seedtest3 CALION_FIXED_DESIGN=output/v12/_designs/SB-HK0-WP8-T146-source.yaml \
  CALION_WARMSTART_DUMP=output/v12/_seedfix_year/SB-HK0-WP8-T146-source/full_solution_dump.json \
  CALION_NODEFILE_DIR=output/v12/_nodefiles CALION_NODEFILE_START=4 CALION_HP_DEFAULT_CHANNEL=off \
  python -m scripts.paper_2.scenario_runner -s SB-S3-HK0 -g 8 > output/v12/_launch/seedtest3_twostage.out 2>&1
echo "=== twostage done rc=$? $(date '+%F %T') ==="
