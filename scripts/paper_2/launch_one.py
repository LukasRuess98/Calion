"""Launch ONE queue job by hand into a CPU slot (bypasses the scheduler's PAUSE flag).

usage: python scripts/paper_2/launch_one.py <tag> <slot A|B>
The job definition is taken from output/_ac/queue.json (same env, warm start, thread count); its state is set to
'running'. The solve is pinned to the slot's CPUs exactly like a scheduler launch.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ac_scheduler as S  # noqa: E402

tag, slot = sys.argv[1], sys.argv[2]
q = S.load_queue()
job = next(j for j in q if j["tag"] == tag)
job["state"] = "running"
S.save_queue(q)
proc, pid = S.launch(job, slot)
S.log(f"MANUAL LAUNCH {tag} slot {slot} python PID {pid}")
print("launched", tag, "python pid", pid, "slot", slot, flush=True)
proc.wait()
S.log(f"MANUAL FINISHED {tag} rc={proc.returncode}")
