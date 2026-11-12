#!/usr/bin/env bash
# v12 D0 Weg AB test at C2 (MM WP 1 MW + TES 14 MWh at j_12, S3, HK0), new code (HX approach 3 K), slot A (CPUs 0-15).
# a) monthly sequence, cap 0.0754 MW: no old MM UB caps exist -> the annual peak of the C2 Weg-A incumbent
#    (0.07535 MW, 0.188 % from its bound) rounded up; 7 d look-ahead, cyclic SOC
# b) full year with the stitched start, MIPGap 0.0005, 4 h
set -uo pipefail
cd "$(dirname "$0")/../../.."
export PYTHONIOENCODING=utf-8
echo "=== Weg AB C2 start $(date '+%F %T') commit $(git rev-parse --short HEAD) ==="
python scripts/paper_2/v12/weg_ab.py --scenario MM-S3-HK0 --design output/v12/_designs/MM-HK0-WP1-T14-source.yaml \
  --work output/v12/_wegab/c2 --cap 0.0754 --threads 16 --cpus 0-15 --year-timelimit 14400
echo "=== Weg AB C2 done rc=$? $(date '+%F %T') ==="
