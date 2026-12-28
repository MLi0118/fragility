#!/bin/bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
for tag in goedel external; do
  if [ -e "$tag/done.json" ]; then continue; fi
  while [ ! -e "$tag/start" ]; do sleep 10; done
  pids=""
  for i in 0 1 2; do
    python3 -B -u collect.py "$tag" worker$i >>"$tag-worker$i.log" 2>&1 &
    pids="$pids $!"
  done
  x=0
  for p in $pids; do wait "$p" || x=1; done
  if [ "$x" -ne 0 ]; then exit 1; fi
  python3 -B -u measure.py "$tag" >"$tag-analysis.log" 2>&1 &
done
wait
