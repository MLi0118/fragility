set -eu
cd "$(dirname "$0")"
export LEAN_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
for tag in dm gw dw gm; do
    while [ ! -f "$tag/start" ]; do sleep 2; done
    if [ ! -f "$tag/done.json" ]; then
        nice -n 5 python3 -B -u isolate.py "$tag" >> "$tag-worker.log" 2>&1
    fi
    python3 -B -u report.py "$tag" > "$tag-report.log" 2>&1 &
done
wait
