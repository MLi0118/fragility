#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
tag="$1"
if [ "$tag" = test ]; then
  python3 -B confirm.py primary > decision.log
  python3 -B -u interval.py > interval.log &
  ipid=$!
  python3 -B recount.py dev test > recount.log
else
  python3 -B recount.py dev > dev-recount.log
fi
python3 -B -u compare.py "$tag" > "$tag-comparison.log" &
cpid=$!
python3 -B -u forecast.py "$tag" > "$tag.log" &
fpid=$!
python3 -B -u diagnostics.py "$tag" > "$tag-diagnostics.log"
python3 -B -u robust.py "$tag" > "$tag-robust.log"
wait "$cpid"
wait "$fpid"
if [ "$tag" = test ]; then wait "$ipid"; fi
echo "$tag completed"
