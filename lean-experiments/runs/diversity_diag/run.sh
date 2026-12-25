#!/bin/bash
set -eu
cd "$(dirname "$0")"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python harvest.py >scan.log
python diagnose.py >analysis.log
python oracle.py
python controls.py
python stratify.py
python specific.py
python robustness.py
python test_diag.py -v >tests.log 2>&1 || { cat tests.log; exit 1; }
cat tests.log
python browse.py
