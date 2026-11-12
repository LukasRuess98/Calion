import os, subprocess, sys, psutil
for scen, design in (("SB-S3-HK2", "output/v12/_designs/SB-HK0-WP8-T146-source.yaml"),
                     ("MM-S3-HK2", "output/v12/_designs/MM-HK0-WP1-T14-source.yaml")):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", CALION_BUILD_ONLY="1", CALION_FIXED_DESIGN=design,
               CALION_OUT_BASE=f"output/v12/_hk2_buildcheck/{scen}", CALION_NO_SOLFILES="1",
               CALION_HP_DEFAULT_CHANNEL="off")
    for k in ("CALION_HORIZON_START", "CALION_HORIZON_END", "CALION_REF_TRL_C", "CALION_REF_TVL_AVG_C",
              "CALION_MDOT_UB_REF", "CALION_MDOT_UB_EXPORT", "CALION_WARMSTART_DUMP"):
        env.pop(k, None)
    with open(f"output/v12/_hk2_buildcheck/{scen}.out", "w", encoding="utf-8") as fh:
        p = subprocess.Popen([sys.executable, "-m", "scripts.paper_2.scenario_runner", "-s", scen, "-g", "1"],
                             env=env, stdout=fh, stderr=subprocess.STDOUT)
        psutil.Process(p.pid).cpu_affinity([32])
        p.wait()
