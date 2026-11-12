import os, subprocess, sys, psutil
env = dict(os.environ, PYTHONIOENCODING="utf-8", CALION_MIPGAP="0.0005", CALION_TIMELIMIT="1800", CALION_MIPFOCUS="3",
           CALION_NO_SOLFILES="1", CALION_OUT_BASE="output/v12/_mmparam/seedcheck/out_binonly",
           CALION_FIXED_DESIGN="output/v12/_designs/MM-HK0-WP1-T14-source.yaml", CALION_HP_DEFAULT_CHANNEL="off",
           CALION_WARMSTART_DUMP="output/v12/_mmparam/seedcheck/binonly_dump.json",
           CALION_SEED_CHECK="output/v12/_mmparam/seedcheck/seed_check_binonly.json")
for k in ("CALION_WARMSTART_FIXBIN", "CALION_SEED_SKIP", "CALION_SEED_FILL_ZERO"):
    env.pop(k, None)
with open("output/v12/_mmparam/seedcheck/run_binonly.out", "w", encoding="utf-8") as fh:
    p = subprocess.Popen([sys.executable, "-m", "scripts.paper_2.scenario_runner", "-s", "MM-S3-HK0", "-g", "1"],
                         env=env, stdout=fh, stderr=subprocess.STDOUT)
    psutil.Process(p.pid).cpu_affinity([32])
    p.wait()
