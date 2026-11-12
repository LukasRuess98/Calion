import os, subprocess, sys, psutil
env = dict(os.environ, PYTHONIOENCODING="utf-8", CALION_MIPGAP="0.0005", CALION_TIMELIMIT="900", CALION_MIPFOCUS="2",
           CALION_NO_SOLFILES="1", CALION_OUT_BASE="output/v12/_wp0src_test/out", CALION_ALLOW_SOURCE_WITHOUT_HP="1",
           CALION_FIXED_DESIGN="output/v12/_designs/MM-HK0-WP0-T14-source.yaml", CALION_HP_DEFAULT_CHANNEL="off")
for k in ("CALION_WARMSTART_DUMP", "CALION_WARMSTART_FIXBIN", "CALION_SEED_SKIP", "CALION_SEED_FILL_ZERO"):
    env.pop(k, None)
with open("output/v12/_wp0src_test/run.out", "w", encoding="utf-8") as fh:
    p = subprocess.Popen([sys.executable, "-m", "scripts.paper_2.scenario_runner", "-s", "MM-S3-HK0", "-g", "1"],
                         env=env, stdout=fh, stderr=subprocess.STDOUT)
    psutil.Process(p.pid).cpu_affinity([32])
    p.wait()
