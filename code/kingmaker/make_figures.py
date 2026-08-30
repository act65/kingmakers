"""Regenerate every figure for papers/kingmakers, deterministically.

    python -m kingmaker.make_figures        (from the code/ directory)
"""
from __future__ import annotations

import os

from kingmaker.experiments import ALL_FIGURES


def main() -> None:
    for fn in ALL_FIGURES:
        print(f"{fn.__name__} ...", flush=True)
        print("  ->", os.path.basename(fn()))


if __name__ == "__main__":
    main()
