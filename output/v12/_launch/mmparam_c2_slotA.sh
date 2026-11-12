#!/usr/bin/env bash
# v12 (author 2026-11-12): MM parameter test, C2 design, Weg A (no monthly sequence), MIPFocus=3, Cuts=2 (config),
# 2 h total incl. two-stage start from C0 (MM-S0-HK0-PIN0). Rule: width <= 0.12 % after 2 h -> these parameters
# for all MM points, else the standard.
cd "$(dirname "$0")/../../.."
export PYTHONIOENCODING=utf-8
echo "=== mmparam C2 start $(date '+%F %T') commit $(git rev-parse --short HEAD) ==="
python scripts/paper_2/v12/mm_wega.py --scenario MM-S3-HK0 --design output/v12/_designs/MM-HK0-WP1-T14-source.yaml \
  --seed output/v12/MM-S0-HK0-PIN0/full_solution_dump.json --work output/v12/_mmparam/c2 --cpus 0-15 --threads 16 \
  --mipfocus 3 --total-limit 7200 --stage1-limit 900
echo "=== mmparam C2 done rc=$? $(date '+%F %T') ==="
