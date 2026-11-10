#!/usr/bin/env bash
# v12 C3 (Weg A for C1): fixed design SB WP 8 MW + TES 146 MWh at j_man (S3), HK0, MIPGap 0.05 %, 12 h, slot A (CPUs 0-15)
# Warm start: post-junction-fix C0 SB dump. No SEED_FILL_ZERO: zero-filling the TES energy violated E_min (5 % = 7.3 MWh)
# and Gurobi rejected the start (c1_sb_prejunction_rejectedstart.out, c1_sb_wegA_rejectedstart.out: the C0 dump itself
# carries tes_sb_E=0). CALION_SEED_SKIP leaves the TES vars (and fixed-design HP size vars) unset; Gurobi completes them.
cd "$(dirname "$0")/../../.."
export PYTHONIOENCODING=utf-8 CALION_RUN_TAG=v12 CALION_MIPGAP=0.0005 CALION_TIMELIMIT=43200 CALION_MIPFOCUS=3
export CALION_FIXED_DESIGN=output/v12/_designs/SB-HK0-WP8-T146-source.yaml
export CALION_WARMSTART_DUMP=output/v12/SB-S0-HK0-PIN0/full_solution_dump.json CALION_SEED_SKIP=tes_sb_,hp_sb_build,hp_sb_cap_mw
export CALION_NODEFILE_DIR=output/v12/_nodefiles CALION_NODEFILE_START=4 CALION_HP_DEFAULT_CHANNEL=off
echo "=== v12 C1 Weg A SB-HK0-WP8-T146-source start $(date '+%F %T') commit $(git rev-parse --short HEAD) ==="
python -m scripts.paper_2.scenario_runner -s SB-S3-HK0 -g 16
rc=$?
echo "=== finished rc=$rc $(date '+%F %T') ==="
exit $rc
