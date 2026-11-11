#!/usr/bin/env bash
# v12 slot A (CPUs 0-15), 2026-11-11: C1 v2 sequential hand-off UB at the caps of the binding LB region
# (0.15/0.2/0.25 MW; the chain4 UB at 0.4 MW = 23,450,729 EUR carries r*0.4 MW = 50,896 EUR demand charge).
# Three UB instances (1 block at a time, 4 threads each) + the extra-caps LB instance resumed with 1 worker.
# All share output/v12/_b9/c1v2: lambda rounds and the 0-0.4 MW final pass are re-used, each writes its own json.
set -uo pipefail
cd "$(dirname "$0")/../../.."
echo "=== slot A UB caps start $(date '+%F %T') commit $(git rev-parse --short HEAD) ==="
COMMON=(--threads 4 --timelimit 3600 --gap 0.0002 --scenario SB-S3-HK0
  --design output/v12/_designs/SB-HK0-WP8-T146-source.yaml --work output/v12/_b9/c1v2
  --ref-trl 61.528991 --ref-tvl 99.876927 --lambda0 40 --lb-iters 4 --lambda-step 0.1 --anchor-cap 0.25)
GRID=0.0,0.05,0.1,0.15,0.2,0.25,0.3,0.4
i=0
for c in 0.15 0.2 0.25; do
  python scripts/paper_2/v12/decompose.py "${COMMON[@]}" --workers 1 --cpus $((4*i))-$((4*i+3)) --caps $GRID \
    --ub-seq $c --out-json decomposition_ub$c.json > output/v12/_launch/slotA_ub$c.out 2>&1 &
  i=$((i+1))
done
python scripts/paper_2/v12/decompose.py "${COMMON[@]}" --workers 1 --cpus 12-15 \
  --caps $GRID,0.5,0.6,0.75,1.0,1.5,2.0,3.0 --ub-seq "" --out-json decomposition_extracaps.json \
  > output/v12/_launch/slotA_extracaps2.out 2>&1 &
wait
echo "=== slot A UB caps + extra caps done $(date '+%F %T') ==="
