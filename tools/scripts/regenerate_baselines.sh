#!/usr/bin/env bash
# Regenerate metadata-mode baseline artifacts under results/baselines/.
#
# Usage:  bash tools/scripts/regenerate_baselines.sh [PYTHON]
#
# Layout: results/baselines/<plugin>/<benchmark>/{metrics.json,run.md,...}
#
# This script intentionally uses metadata mode so it works without ROS
# installed. ROS-mode baselines should be promoted from results/latest after
# a clean `make bench-ros` run, not generated here.
set -euo pipefail

PYTHON="${1:-python3}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

export PYTHONPATH="src/nav2_playground_eval:src/nav2_playground_viz:${PYTHONPATH:-}"

# plugin_id benchmark_id pairs
pairs=(
  "builtin_navfn_rpp           smoke"
  "builtin_navfn_rpp           static_basic"
  "builtin_navfn_rpp           planner_basic"
  "builtin_navfn_rpp           controller_basic"
  "builtin_smac2d_rpp          static_basic"
  "builtin_smac2d_rpp          planner_basic"
  "builtin_theta_star_dwb      static_basic"
  "builtin_theta_star_dwb      planner_basic"
  "builtin_smac2d_mppi         controller_basic"
  "pg_straightline_planner     smoke"
  "pg_straightline_planner     planner_basic"
  "pg_pure_pursuit_controller  smoke"
  "pg_pure_pursuit_controller  controller_basic"
)

for pair in "${pairs[@]}"; do
  read -r plugin benchmark <<<"$pair"
  out="results/baselines/${plugin}/${benchmark}"
  echo "[baseline] ${plugin} / ${benchmark} -> ${out}"
  "$PYTHON" -m nav2_playground_eval.cli bench \
    --benchmark "$benchmark" \
    --plugin "$plugin" \
    --output-dir "$out" \
    --execution-mode metadata
done

echo "Baselines regenerated under results/baselines/"
