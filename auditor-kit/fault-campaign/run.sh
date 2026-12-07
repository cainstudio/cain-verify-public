#!/bin/sh
# One command: check the pinned packages, run the full campaign, recompute the summary from the raw records.
#   ./run.sh OUT_DIR [extra run_campaign.py arguments, e.g. --jobs 4 or --trials 5]
set -eu
here=$(cd "$(dirname "$0")" && pwd)
out=${1:?usage: run.sh OUT_DIR [run_campaign.py arguments]}
shift
python3 "$here/check_lock.py" "$here/requirements.lock"
python3 "$here/run_campaign.py" --out "$out" "$@" || echo "run_campaign.py exit $? (non-zero means some trial was not as expected)"
python3 "$here/recompute_summary.py" "$out/trials.jsonl" --check "$out/summary.json"
