#!/usr/bin/env bash
# v12 (2026-11-11, author): design-aware partial MIP start test (f7f24ca) on the C1 design, full year, new code
# (HX approach 27ac444). Seed = SB-S0-PIN0 dump; HP/TES vars are left unset automatically (size 0 in the seed).
# Only the start acceptance matters ("Loaded user MIP start with objective"); 30 min limit, isolated out base.
set -euo pipefail
cd "$(dirname "$0")/../../.."
export PYTHONIOENCODING=utf-8 CALION_MIPGAP=0.0005 CALION_TIMELIMIT=1800 CALION_MIPFOCUS=3 CALION_NO_SOLFILES=1
export CALION_OUT_BASE=output/v12/_seedtest CALION_FIXED_DESIGN=output/v12/_designs/SB-HK0-WP8-T146-source.yaml
export CALION_WARMSTART_DUMP=output/v12/SB-S0-HK0-PIN0/full_solution_dump.json
export CALION_NODEFILE_DIR=output/v12/_nodefiles CALION_NODEFILE_START=4 CALION_HP_DEFAULT_CHANNEL=off
python -m scripts.paper_2.scenario_runner -s SB-S3-HK0 -g 8 > output/v12/_launch/seedtest_c1.out 2>&1
echo "=== seedtest done $(date '+%F %T') ==="
