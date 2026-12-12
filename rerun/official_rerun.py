"""The one holdout rerun: runs the locked run_analysis.py unchanged, as `run_analysis.py holdout`,
with DuckDB on one thread."""
import faulthandler
import os
import runpy
import sys
from pathlib import Path

faulthandler.enable(all_threads=True)
STUDY = Path.home() / "dev/mono.study-007-early-topics/labs/studies/007-early-topic-coverage"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import single_thread  # noqa: E402,F401

os.chdir(STUDY)
sys.path.insert(0, str(STUDY))
sys.argv = [str(STUDY / "run_analysis.py"), "holdout"]
print(f"threads in process: {len(os.listdir('/proc/self/task'))}", file=sys.stderr, flush=True)
runpy.run_path(str(STUDY / "run_analysis.py"), run_name="__main__")
