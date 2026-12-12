"""Corruption check for the holdout rerun: the same locked stage on the same data, run a second time at
the same moment. Its output is compared with the official output by key path only and is never read or
published. Writes twin-holdout.json next to this file and prints nothing about results."""
import faulthandler
import json
import os
import sys
from pathlib import Path

faulthandler.enable(all_threads=True)
HERE = Path(__file__).resolve().parent
STUDY = Path.home() / "dev/mono.study-007-early-topics/labs/studies/007-early-topic-coverage"
sys.path.insert(0, str(HERE))
import single_thread  # noqa: E402,F401
import duckdb  # noqa: E402

sys.path.insert(0, str(STUDY))
import freeze as fz  # noqa: E402
import run_analysis as ra  # noqa: E402

ra.HOLDOUT_MARK = HERE / "twin-mark.md"
ra.holdout_read_before = lambda: ""
print(f"threads in process: {len(os.listdir('/proc/self/task'))}", file=sys.stderr, flush=True)
con = duckdb.connect(str(ra.STORE), read_only=True)
res = ra.stage_holdout(con, fz.read_gate())
(HERE / "twin-holdout.json").write_text(json.dumps(res, indent=2, default=str))
print("twin done", file=sys.stderr, flush=True)
