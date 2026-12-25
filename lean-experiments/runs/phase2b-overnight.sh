#!/bin/bash
set -euo pipefail
cd /home/bruinml/ray_proof_fragility
export PATH=/home/bruinml/.elan/bin:/home/bruinml/miniconda3/bin:/usr/local/bin:/usr/bin:/bin
unset OMP_PLACES OMP_PROC_BIND
exec 9>runs/phase2b/overnight.lock
flock -n 9 || exit 1
log=runs/phase2b/overnight.log
exec > >(tee -a "$log") 2>&1
note() { echo "$(date -Is) $*"; }
isolated() {
    bwrap --ro-bind / / --dev /dev --proc /proc --tmpfs /tmp --bind "$PWD/runs" "$PWD/runs" --unshare-net --unshare-pid --die-with-parent --chdir "$PWD" -- python3 -B -u "$@"
}
note "Monitoring existing pilot. Waiting for its shell, audit and decoder to exit."
while ps -p 1787727,1787728,1788021 -o stat= | grep -q "^[^Z]"; do
    tail -1 runs/audit-retry.log | cut -c1-160
    sleep 60
done
for attempt in 1 2 3; do
    if [[ -s runs/phase2b/analysis.json ]]; then break; fi
    note "Resuming incomplete work from checkpoints, attempt $attempt."
    if [[ ! -s runs/phase2b/summary.json ]]; then
        if ! isolated audit_pilot.py; then
            note "Audit stopped. Check output above."
            sleep 60
            continue
        fi
    fi
    if isolated pilot_analysis.py; then break; fi
    sleep 60
done
if [[ -s runs/phase2b/analysis.json ]]; then
    note "Complete. Results in runs/phase2b/analysis.json"
else
    note "Incomplete. Review runs/phase2b/overnight.log"
    exit 1
fi
