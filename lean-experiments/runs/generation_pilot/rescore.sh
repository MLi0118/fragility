#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PYTHONPATH=../.. PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python validate.py
python score.py
python gate.py
python ablate.py
python report_tables.py
python frontier.py
