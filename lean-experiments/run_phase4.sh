#!/bin/bash
# Resume saved generation and verification stages or start a new one.
set -euo pipefail
export OMP_WAIT_POLICY=PASSIVE GOMP_SPINCOUNT=0 OPENBLAS_NUM_THREADS=1
m=$1
case "$m" in
    goedel|deepseek) ;;
    *) exit 2 ;;
esac
for stage in initial extra; do
    args=()
    if [ "$stage" = extra ]; then args=(--extra); fi
    stem=runs/4_${m}_${stage}
    python3 -u phase4.py "$m" "${args[@]}" >> "$stem.log" 2>&1 &
    run=$!
    python3 -u phase4_check.py "$m" "${args[@]}" --watch >> "${stem}_verify.log" 2>&1 &
    check=$!
    if ! wait "$run"; then
        kill "$check" || true
        tail -10 "$stem.log"
        exit 1
    fi
    wait "$check" || { tail -10 "${stem}_verify.log"; exit 1; }
    python3 -u phase4_check.py "$m" "${args[@]}" --audit > "${stem}_audit.log" 2>&1 &
    if [ "$stage" = initial ]; then first=$!; else last=$!; fi
done
wait "$first"
wait "$last"
