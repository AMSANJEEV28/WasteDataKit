"""Run this script from the repository root."""

import argparse

from wastedatakit.benchmarks import run_benchmarks
from wastedatakit.utils import read_yaml

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--config", default="benchmarks/quick.yaml")
    p.add_argument("--output", default="outputs/benchmarks")
    args = p.parse_args()
    print(
        run_benchmarks(**read_yaml(args.config), output=args.output, progress=print)
        .groupby("experiment")
        .size()
    )
