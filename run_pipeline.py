#!/usr/bin/env python3
"""Runs load_data.py, then src/part2-4 in order. Invoked by `make pipeline`."""

import os
import subprocess
import sys

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))


def run(script_path: str, cwd: str = ROOT_DIR) -> None:
    print(f"\n{'=' * 60}\nRunning {os.path.relpath(script_path, ROOT_DIR)}\n{'=' * 60}")
    result = subprocess.run([sys.executable, script_path], cwd=cwd)
    if result.returncode != 0:
        print(f"FAILED: {script_path}", file=sys.stderr)
        sys.exit(result.returncode)


def main() -> None:
    run(os.path.join(ROOT_DIR, "load_data.py"))
    run(os.path.join(ROOT_DIR, "src", "part2_frequencies.py"))
    run(os.path.join(ROOT_DIR, "src", "part3_stats.py"))
    run(os.path.join(ROOT_DIR, "src", "part4_subset.py"))
    print("\nPipeline complete. Outputs written to ./output/")


if __name__ == "__main__":
    main()
