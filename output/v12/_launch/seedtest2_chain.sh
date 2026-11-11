#!/usr/bin/env bash
# v12 (2026-11-11): (1) partial start with a larger completion budget (StartNodeLimit 20000), C1 design, full year;
# (2) only if (1) is rejected: full year with all PIN0 binaries FIXED (HP/TES free) -> does a completion exist at all?
# CPUs 0-11 (pinned by the caller), 8 threads, isolated out bases, 30 min each.
set -uo pipefail
cd "$(dirname "$0")/../../.."
until grep -q "seedtest done" output/v12/_launch/seedtest_c1.log 2>/dev/null; do sleep 30; done
common() { env PYTHONIOENCODING=utf-8 CALION_MIPGAP=0.0005 CALION_TIMELIMIT=1800 CALION_MIPFOCUS=3 CALION_NO_SOLFILES=1 \
  CALION_FIXED_DESIGN=output/v12/_designs/SB-HK0-WP8-T146-source.yaml \
  CALION_WARMSTART_DUMP=output/v12/SB-S0-HK0-PIN0/full_solution_dump.json \
  CALION_NODEFILE_DIR=output/v12/_nodefiles CALION_NODEFILE_START=4 CALION_HP_DEFAULT_CHANNEL=off "$@"; }
common CALION_OUT_BASE=output/v12/_seedtest2 CALION_START_NODE_LIMIT=20000 \
  python -m scripts.paper_2.scenario_runner -s SB-S3-HK0 -g 8 > output/v12/_launch/seedtest2_snl.out 2>&1
echo "=== snl done $(date '+%F %T') ==="
if grep -q "gurobipy - INFO - Loaded user MIP start" output/v12/_launch/seedtest2_snl.out; then
  echo "=== start accepted with StartNodeLimit, skip fixbin ==="; exit 0; fi
common CALION_OUT_BASE=output/v12/_seedfix_year CALION_WARMSTART_FIXBIN=1 \
  python -m scripts.paper_2.scenario_runner -s SB-S3-HK0 -g 8 > output/v12/_launch/seedtest2_fixbin.out 2>&1
echo "=== fixbin done $(date '+%F %T') ==="
