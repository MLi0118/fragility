#!/bin/bash
set -eu
cd "$(dirname "$0")"
python3 -B check_environment.py
python3 -B tests.py
python3 -B guard_tests.py
python3 -B report.py
python3 -B independence.py
python3 -B summarize_cost.py
python3 -B power_table.py
python3 -B ../branching/audit/checks.py
python3 -B pins.py
python3 -B review_study.py
