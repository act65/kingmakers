#!/bin/sh
# Every experiment in the paper, in order of cost. Safe to rerun: units are cached.
set -e
export OMP_NUM_THREADS=1 PYTHONUNBUFFERED=1
W=${1:-7}
for name in canonical patience voting phase simplex opposition lean centre chambers thresholds; do
  echo "=== $name ==="
  uv run python code/experiments/run.py "$name" --workers "$W"
done
