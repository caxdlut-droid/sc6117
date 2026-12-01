"""Single entry point for the Startup Validator (M1-M5).

The modules live in m1_m5/ (their own uv project, Python 3.12). This file forwards
every argument to m1_m5/run.py, so from the repository root:

  uv run --project m1_m5 python main.py profile
  uv run --project m1_m5 python main.py idea --text "..."
  uv run --project m1_m5 python main.py collect --hn --queries "split bills" --play com.Splitwise.SplitwiseMobile
  uv run --project m1_m5 python main.py validate --domain "shared living expenses"

Data (data/sv.db) and outputs (outputs/report.md) are read and written inside m1_m5/."""
import os
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent / "m1_m5"

if __name__ == "__main__":
    os.chdir(HERE)
    sys.path.insert(0, str(HERE))
    sys.argv[0] = str(HERE / "run.py")
    runpy.run_path(str(HERE / "run.py"), run_name="__main__")
