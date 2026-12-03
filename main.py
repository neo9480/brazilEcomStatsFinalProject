"""Run the complete Olist delivery-analysis pipeline."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
VENV_PYTHON = ROOT / ".venv" / "Scripts" / "python.exe"
PYTHON = str(VENV_PYTHON if VENV_PYTHON.is_file() else sys.executable)

STAGES = [
    "01_prepare.py",
    "02_analysis.py",
    "03_model.py",
    "04_build_ppt.py",
]


def main() -> None:
    for stage in STAGES:
        stage_path = SRC / stage
        print(f"\nRunning {stage}...")
        subprocess.run([PYTHON, str(stage_path)], cwd=ROOT, check=True)

    required_outputs = [
        ROOT / "output" / "docs" / "analysis_orders.csv",
        ROOT / "output" / "docs" / "prep_log.txt",
        ROOT / "output" / "docs" / "results.json",
        ROOT / "output" / "docs" / "Olist_Delivery_Analysis.pptx",
        *[
            ROOT / "output" / "figures" / f"0{i}_{name}.png"
            for i, name in enumerate(
                ("distribution", "eda", "tests", "regression", "timeseries"),
                start=1,
            )
        ],
        ROOT / "output" / "figures" / "06_model.png",
    ]

    missing = [str(path) for path in required_outputs if not path.is_file()]
    if missing:
        raise RuntimeError("Missing output files:\n" + "\n".join(missing))

    print("\nPipeline complete.")
    print("Figures: output/figures/")
    print("Documents and data outputs: output/docs/")


if __name__ == "__main__":
    main()
