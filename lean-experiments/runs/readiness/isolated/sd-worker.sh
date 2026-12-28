set -eu
cd "$(dirname "$0")"
export LEAN_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
while [ ! -f sd/start ]; do sleep 30; done
if [ ! -f sd/done.json ]; then nice -n 5 python3 -B -u strata.py verifier >> sd-worker.log 2>&1; fi
python3 -B -u strata_report.py > sd-report.log 2>&1
