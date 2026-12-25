#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PYTHONPATH=../.. PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python validate.py
python score.py fresh archive
python steps.py
python stripped.py
python costs.py
python routing.py
python budget.py
python savings.py
