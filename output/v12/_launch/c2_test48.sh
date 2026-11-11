#!/usr/bin/env bash
# v12 C2 pre-check (author 2026-11-11): 48 h with CALION_NO_SOLFILES=1 -> end dumps (full_solution_dump.json,
# hourly exports) must still be written; build log must show no tes_main pressure-rating constraint (c4f50cc).
# Same env as C2 except horizon + isolated out base (never the real C2 result dir).
set -euo pipefail
cd "$(dirname "$0")/../../.."
export PYTHONIOENCODING=utf-8 CALION_MIPGAP=0.0005 CALION_TIMELIMIT=1800 CALION_MIPFOCUS=3 CALION_NO_SOLFILES=1
export CALION_OUT_BASE=output/v12/_test48 CALION_HORIZON_START="2025-01-16 00:00" CALION_HORIZON_END="2025-01-17 23:00"
export CALION_FIXED_DESIGN=output/v12/_designs/MM-HK0-WP1-T14-source.yaml CALION_HP_DEFAULT_CHANNEL=off
export CALION_NODEFILE_DIR=output/v12/_nodefiles CALION_NODEFILE_START=4
python -m scripts.paper_2.scenario_runner -s MM-S3-HK0 -g 16 > output/v12/_launch/c2_test48.out 2>&1
echo "=== test48 done $(date '+%F %T') ==="
