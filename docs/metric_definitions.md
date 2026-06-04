# Metric Definitions

Every result artifact carries `schema_version` and the metric block below.
Names, units, and ranges should not change without updating this file, the
runner, the reports, and any baseline artifacts in the same PR.

## Where Each Metric Appears

- `results/<id>/metrics.json` — full record per run (single-run shape) or
  under `runs[]` for batch runs.
- `results/<id>/summary.csv` — one row per run, flattened with the
  identifiers below.
- `results/<id>/run.md` / `report.md` / `report.html` — human-readable
  aggregates plus per-run details.

## Run Identifiers (in `run` block and `summary.csv`)

| Field | Type | Notes |
| --- | --- | --- |
| `plugin_id` | string | Matches `registry/plugins.yaml`. |
| `scenario_id` | string | Matches `registry/scenarios.yaml`. |
| `benchmark_id` | string | Matches `registry/benchmarks.yaml` (or `ad_hoc` for one-off `nav2pg run`). |
| `seed` | int | Determines RNG inputs that are seed-aware (e.g. smoothness proxy). |
| `execution_mode` | `"metadata"` \| `"ros"` | Set by `--execution-mode`; the same scenario can produce very different numbers in the two modes. |
| `started_at` | ISO 8601 UTC | Wall-clock start of the run, set by the runner. |
| `ros_distro` | string | Always `"jazzy"` in MVP. |

## Outcome (in `outcome` block)

| Field | Type | Notes |
| --- | --- | --- |
| `success` | bool | True iff no timeout and no error. Authoritative pass/fail. |
| `timeout` | bool | True iff the runtime cap was reached without a terminal action result. |
| `error_code` | string \| null | `null` on success; otherwise from the taxonomy in [`known_failure_modes.md`](known_failure_modes.md). |

## Metrics (in `metrics` block)

| Field | Unit | Typical range | Metadata mode | ROS mode |
| --- | --- | --- | --- | --- |
| `time_to_goal_s` | seconds | 0 – `runtime.timeout_s` | `path_length / nominal_speed`, deterministic per plugin. | Measured from goal dispatch to terminal action result. |
| `distance_traveled_m` | meters | 0 – tens | Polyline length from `task.start` through `task.goals`. | Integrated odometry. |
| `final_position_error_m` | meters | 0 – a few | `0.05` on success; full Euclidean error on synthesized failure. | Euclidean distance from final odom pose to final goal. |
| `final_yaw_error_rad` | radians | 0 – `pi` | `0.05` on success; `pi` on failure. | Absolute yaw error wrapped to `[0, pi]`. |
| `mean_cmd_speed_mps` | m/s | 0 – ~1 | Nominal plugin speed (0.25–0.35). | Mean `abs(cmd_vel.linear.x)` over all samples; falls back to `distance / elapsed` if no samples arrived. |
| `max_cmd_speed_mps` | m/s | 0 – ~1 | Nominal speed × small inflation for MPPI-style stacks. | Max `abs(cmd_vel.linear.x)` observed. |
| `cmd_vel_smoothness` | m/s (per sample) | 0 – ~0.1 | Seed-aware proxy from `metrics.smoothness`. | Mean absolute difference between consecutive `cmd_vel.linear.x` samples; lower is smoother, `0` if fewer than 2 samples. |
| `recovery_count` | int | 0+ | Always 0 (no metadata simulation of recoveries). | Number of Nav2 recovery behaviors invoked. |

`mean_cmd_speed_mps`, `max_cmd_speed_mps`, and `cmd_vel_smoothness` are
*proxies* in metadata mode. In ROS mode they are measured from a
`/cmd_vel` subscription in `ros_runner.py`: `mean_cmd_speed_mps` /
`max_cmd_speed_mps` come from `abs(cmd_vel.linear.x)` and
`cmd_vel_smoothness` is the mean absolute difference between consecutive
samples. Compare modes intentionally, not by accident.

## MVP Does Not Define A Scalar Score

Navigation trade-offs are scenario-dependent. Benchmark cards should show
the metric *vector*. Soft PR gates may compare metric deltas between a PR
and its baseline; hard PR gates should stick to `success`, `timeout`,
schema validity, and `require_success_for` plugins from
[`adding_a_benchmark.md`](adding_a_benchmark.md).

## Changing Or Adding Metrics

When adding a new metric:

1. Add the field to `nav2_playground_eval/runner.py` (`_metadata_result`)
   and to `ros_runner.run_ros_navigation` so both modes write it.
2. Add the column to `write_summary_csv` in the same module.
3. Update `nav2_playground_eval/reports/aggregate.py` if it should appear
   in per-plugin aggregates.
4. Update this file's table (unit, range, mode-specific computation).
5. Bump baseline artifacts under `results/baselines/` so the new field is
   present in the canonical comparison data.
