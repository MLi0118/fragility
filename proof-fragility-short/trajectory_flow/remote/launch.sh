#!/usr/bin/env bash
# Run from the isolated experiment directory with the team project as argument.
set -eu
umask 077
export PATH="$HOME/.elan/bin:$PATH" OPENBLAS_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE GOMP_SPINCOUNT=0
exec 9>study.lock
flock -n 9 || exit 1
trap 'echo "Exit code $? at $(date -u)"' EXIT
nice -n 10 env/bin/python -B -u run.py "$1" study --cap 1024 --rounds 4 --threads 9 --slots 12
env/bin/python summarize.py study >study/report.txt
nice -n 10 env/bin/python -B audit.py "$1" study
