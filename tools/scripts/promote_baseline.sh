#!/usr/bin/env bash
# Promote a freshly-run results directory into the baselines tree.
#
# Usage:
#   tools/scripts/promote_baseline.sh <plugin_id> <benchmark_id> [results_dir]
#
# Defaults:
#   results_dir = results/latest
#   destination = results/baselines/<plugin_id>/<benchmark_id>/
#
# The destination is *replaced* (not merged) so the leaderboard always
# reflects the latest promoted run for that plugin/benchmark pair.
#
# This is intentionally a manual operation. ROS-mode runs are slow and
# sometimes flaky; promotion should happen after a clean run, not on
# every CI invocation.
set -euo pipefail

if [ "$#" -lt 2 ]; then
  echo "usage: $0 <plugin_id> <benchmark_id> [results_dir]" >&2
  exit 64
fi

PLUGIN_ID="$1"
BENCHMARK_ID="$2"
RESULTS_DIR="${3:-results/latest}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

if [ ! -f "${RESULTS_DIR}/metrics.json" ]; then
  echo "ERROR: ${RESULTS_DIR}/metrics.json not found" >&2
  exit 65
fi

DEST="results/baselines/${PLUGIN_ID}/${BENCHMARK_ID}"
echo "[promote] ${RESULTS_DIR} -> ${DEST}"
rm -rf "${DEST}"
mkdir -p "${DEST}"

shopt -s dotglob nullglob
for entry in "${RESULTS_DIR}"/*; do
  cp -R "${entry}" "${DEST}/"
done
shopt -u dotglob nullglob

echo "[promote] done"
