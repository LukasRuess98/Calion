#!/usr/bin/env bash
# v12 slot A (CPUs 0-15): C1 v2 extra peak caps 0.5-3.0 MW. The approved 8-cap grid topped out at 0.4 MW, so the
# interval [0.4, inf) used the uncapped block sum (23.04 M EUR; blocks buy grid power for the e-boiler) and gave
# LB 23.09 M EUR, 1.4 % below the other intervals. r*c must exceed ~0.38 M EUR -> caps up to 3.0 MW.
# Starts after C1 Weg A (run_c1_sb_wegA.sh) has finished on slot A. Same work dir: lambda rounds and the 0-0.4 caps
# are re-used from their run dirs; no UB pass here (the chain4 instance on slot B does it); own result file.
set -euo pipefail
cd "$(dirname "$0")/../../.."
until grep -q "finished rc" output/v12/_launch/c1_sb_wegA.out; do sleep 60; done
echo "=== slot A extra caps start $(date '+%F %T') commit $(git rev-parse --short HEAD) ==="
python scripts/paper_2/v12/decompose.py --workers 4 --threads 4 --cpus 0-15 --timelimit 3600 --gap 0.0002 \
  --scenario SB-S3-HK0 --design output/v12/_designs/SB-HK0-WP8-T146-source.yaml --work output/v12/_b9/c1v2 \
  --ref-trl 61.528991 --ref-tvl 99.876927 --caps 0.0,0.05,0.1,0.15,0.2,0.25,0.3,0.4,0.5,0.6,0.75,1.0,1.5,2.0,3.0 \
  --lambda0 40 --lb-iters 4 --lambda-step 0.1 --anchor-cap 0.25 --ub-seq "" --out-json decomposition_extracaps.json
echo "=== slot A extra caps done $(date '+%F %T') ==="
