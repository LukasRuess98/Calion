#!/usr/bin/env bash
# v12 C1 Weg B LB acceleration (author 2026-11-11): compute the 3 MW stage first; then a stage P_i < 3 is skipped
# when r*P_i + sum_k LB_k(3 MW) >= UB* (valid: LB_k(P) is nonincreasing in P, so for any annual peak in [P_i, 3]
# cost >= r*P_i + sum_k LB_k(3)). [3, inf) uses the uncapped block bounds (already cached in final/cap_inf).
# Replaces the 0.6..3.0 sweep of slotA_c1_ubcaps.sh (extracaps instance stopped 2026-11-11 ~08:40).
set -euo pipefail
cd "$(dirname "$0")/../../.."
python scripts/paper_2/v12/decompose.py --threads 4 --timelimit 3600 --gap 0.0002 --scenario SB-S3-HK0 \
  --design output/v12/_designs/SB-HK0-WP8-T146-source.yaml --work output/v12/_b9/c1v2 \
  --ref-trl 61.528991 --ref-tvl 99.876927 --lambda0 40 --lb-iters 4 --lambda-step 0.1 --anchor-cap 0.25 \
  --workers ${WORKERS:-1} --cpus ${CPUS:-12-15} --caps 0.0,0.05,0.1,0.15,0.2,0.25,0.3,0.4,0.5,3.0 --ub-seq "" \
  --out-json decomposition_cap3.json
echo "=== cap3 done $(date '+%F %T') ==="
