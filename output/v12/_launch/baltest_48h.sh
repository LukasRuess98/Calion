#!/usr/bin/env bash
# v12 (2026-11-11, author): balance merge test. 48 h runs with the new code export balance_terms.json (the
# model-registered node terms). (1) MM C2 design: model route (validation.json) vs dump route on the same run.
# (2) SB C1 design: spec for the C1 full-year dump. (3)/(4) SB-REF-HK0 / SB-S1-HK0: specs for the v10 C1/C2 dumps.
# Var names do not depend on the horizon. Isolated out base; -g 3 marks these processes for CPU pinning (0-3).
set -uo pipefail
cd "$(dirname "$0")/../../.."
run() {  # $1 tag, $2 scenario, $3 fixed design or ""
  env PYTHONIOENCODING=utf-8 CALION_MIPGAP=0.005 CALION_TIMELIMIT=1200 CALION_MIPFOCUS=3 CALION_NO_SOLFILES=1 \
      CALION_HP_DEFAULT_CHANNEL=off "CALION_HORIZON_START=2025-01-16 00:00" "CALION_HORIZON_END=2025-01-17 23:00" \
      CALION_OUT_BASE=output/v12/_baltest/$1 ${3:+CALION_FIXED_DESIGN=$3} \
      python -m scripts.paper_2.scenario_runner -s $2 -g 3 > output/v12/_baltest/$1.out 2>&1
  echo "=== $1 rc=$? $(date '+%F %T') ==="
}
mkdir -p output/v12/_baltest
run mm_c2 MM-S3-HK0 output/v12/_designs/MM-HK0-WP1-T14-source.yaml
run sb_c1 SB-S3-HK0 output/v12/_designs/SB-HK0-WP8-T146-source.yaml
run sb_ref SB-REF-HK0 ""
run sb_s1 SB-S1-HK0 ""
echo "=== baltest done $(date '+%F %T') ==="
