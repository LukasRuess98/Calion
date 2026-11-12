#!/usr/bin/env bash
# v12 D0 Weg AB test at C1 (SB WP 8 MW + TES 146 MWh at j_man, S3, HK0), new code (HX approach 3 K), slot B (CPUs 16-31).
# a) monthly sequence, cap 0.25 MW (best of the old UBs 0.15/0.2/0.25), 7 d look-ahead, cyclic SOC
# b) full year with the stitched start, MIPGap 0.0005, 4 h
set -uo pipefail
cd "$(dirname "$0")/../../.."
export PYTHONIOENCODING=utf-8
echo "=== Weg AB C1 start $(date '+%F %T') commit $(git rev-parse --short HEAD) ==="
python scripts/paper_2/v12/weg_ab.py --scenario SB-S3-HK0 --design output/v12/_designs/SB-HK0-WP8-T146-source.yaml \
  --work output/v12/_wegab/c1 --cap 0.25 --threads 16 --cpus 16-31 --year-timelimit 14400
echo "=== Weg AB C1 done rc=$? $(date '+%F %T') ==="
