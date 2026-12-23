"""Сборка, тесты и воспроизведение экспериментов, без зависимостей от pip."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", default="all",
                        choices=["all", "build", "test", "experiment"])
    parser.add_argument("--plots", action="store_true", help="построить PNG с помощью matplotlib")
    args = parser.parse_args()
    os.chdir(ROOT)
    Path("build").mkdir(exist_ok=True)
    subprocess.run([os.environ.get("CXX", "g++"), "-std=c++17", "-O2",
                    "-Wall", "-Wextra", "-Wpedantic", "src/main.cpp",
                    "-o", "build/steiner"], check=True)
    if args.action in ("all", "test"):
        subprocess.run([sys.executable, "-m", "unittest", "discover", "-v", "-s", "tests"], check=True)
    if args.action in ("all", "experiment"):
        from experiments.benchmark import reproduce
        reproduce()
        if args.plots:
            from experiments.plots import plot
            plot()


if __name__ == "__main__":
    main()
