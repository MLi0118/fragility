#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export PYTHONPATH=../.. PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python study.py
python route.py
python limits.py
python screen.py
