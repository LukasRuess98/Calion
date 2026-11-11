#!/usr/bin/env bash
# v12 C2 relaunch (author 2026-11-11) after c4f50cc (MM tes_pressure_coupling false). Design unchanged:
# WP 1 MW + TES 14 MWh (median rung) at j_12, S3, HK0. Weg A as planned for D0 (MIPGap 0.0005, 4 h).
# CALION_NO_SOLFILES=1: end dumps verified on the 48 h check (output/v12/_test48, c2_test48.out).
set -euo pipefail
cd "$(dirname "$0")/../../.."
echo "=== C2 relaunch start $(date '+%F %T') commit $(git rev-parse --short HEAD) ==="
export PYTHONIOENCODING=utf-8 CALION_RUN_TAG=v12 CALION_MIPGAP=0.0005 CALION_TIMELIMIT=14400 CALION_MIPFOCUS=3
export CALION_NO_SOLFILES=1
export CALION_FIXED_DESIGN=output/v12/_designs/MM-HK0-WP1-T14-source.yaml
export CALION_WARMSTART_DUMP=output/v12/MM-S0-HK0-PIN0/full_solution_dump.json CALION_SEED_SKIP=tes_main_,hp_main_build,hp_main_cap_mw
export CALION_NODEFILE_DIR=output/v12/_nodefiles CALION_NODEFILE_START=4 CALION_HP_DEFAULT_CHANNEL=off
python -m scripts.paper_2.scenario_runner -s MM-S3-HK0 -g 16 > output/v12/_launch/c2_mm_v2.out 2>&1
test -f output/v12/MM-HK0-WP1-T14-source/meta.json
echo "=== C2 relaunch done $(date '+%F %T') ==="
