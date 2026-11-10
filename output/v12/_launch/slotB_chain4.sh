#!/usr/bin/env bash
# v12 slot B (CPUs 16-31): B9 C1 v2 RESUME after the 2026-11-10 disk-full crash (finished blocks re-used) -> C2 Weg A (MM)
# C2 seed: SEED_SKIP instead of FILL_ZERO (the C0 dump carries tes_main_E=0 < E_min, see run_c1_sb_wegA.sh)
set -euo pipefail
cd "$(dirname "$0")/../../.."
echo "=== chain4 start $(date '+%F %T') commit $(git rev-parse --short HEAD) ==="
python scripts/paper_2/v12/decompose.py --workers 4 --threads 4 --cpus 16-31 --timelimit 3600 --gap 0.0002 \
  --scenario SB-S3-HK0 --design output/v12/_designs/SB-HK0-WP8-T146-source.yaml --work output/v12/_b9/c1v2 \
  --ref-trl 61.528991 --ref-tvl 99.876927 --caps 0.0,0.05,0.1,0.15,0.2,0.25,0.3,0.4 \
  --lambda0 40 --lb-iters 4 --lambda-step 0.1 --anchor-cap 0.25 --ub-seq auto
echo "=== B9 C1 v2 done $(date '+%F %T') ==="
export PYTHONIOENCODING=utf-8 CALION_RUN_TAG=v12 CALION_MIPGAP=0.0005 CALION_TIMELIMIT=14400 CALION_MIPFOCUS=3
export CALION_FIXED_DESIGN=output/v12/_designs/MM-HK0-WP1-T14-source.yaml
export CALION_WARMSTART_DUMP=output/v12/MM-S0-HK0-PIN0/full_solution_dump.json CALION_SEED_SKIP=tes_main_,hp_main_build,hp_main_cap_mw
export CALION_NODEFILE_DIR=output/v12/_nodefiles CALION_NODEFILE_START=4 CALION_HP_DEFAULT_CHANNEL=off
python -m scripts.paper_2.scenario_runner -s MM-S3-HK0 -g 16 > output/v12/_launch/c2_mm.out 2>&1
test -f output/v12/MM-HK0-WP1-T14-source/meta.json
echo "=== chain4 complete (C2 Weg A done) $(date '+%F %T') ==="
