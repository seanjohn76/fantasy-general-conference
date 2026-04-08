import subprocess
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
PYTHON_DIR = ROOT_DIR / "python"


def run_step(script_name: str) -> None:
    script_path = PYTHON_DIR / script_name
    print(f"\nRunning: {script_name}")
    result = subprocess.run([sys.executable, str(script_path)], cwd=ROOT_DIR)
    if result.returncode != 0:
        raise RuntimeError(f"Step failed: {script_name} (exit code {result.returncode})")


def main() -> None:
    steps = [
        "scraper.py",
        "word_variants.py",
        "new_candidate_check.py",
        "write_to_excel.py",
    ]
    for step in steps:
        run_step(step)
    print("\nPipeline complete: all steps finished successfully.")


if __name__ == "__main__":
    main()
