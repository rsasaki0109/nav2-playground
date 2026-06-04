# Execution Modes

`nav2pg run` / `nav2pg bench` (i.e. `make smoke`, `make bench`, `make smoke-ros`,
`make bench-ros`) accept `--execution-mode metadata` or `--execution-mode ros`.
Pick the mode that matches the kind of feedback you need.

## At A Glance

| | `metadata` | `ros` |
| --- | --- | --- |
| Launches Nav2 | No | Yes |
| Requires ROS 2 Jazzy installed | No | Yes |
| Imports `rclpy`, `nav2_simple_commander` | No | Yes |
| Writes `metrics.json`, `summary.csv`, `report.html`, `report.md`, `run.md` | Yes | Yes |
| Writes per-run `runs/<plugin>__<scenario>__seed<n>/launch.log` | No | Yes |
| Writes per-run `nav2_params.generated.yaml` | No | Yes |
| Metric values | Deterministic placeholders derived from registry/scenario | Measured from Nav2 action result, odom, `cmd_vel` |
| Used by | CI lint job, contributor laptops without ROS, schema regression checks | `make smoke-ros`, baseline runs, real plugin comparison |

## Metadata Mode (`--execution-mode metadata`)

What it does:

- Reads the registry / plugin manifest / scenario YAML / benchmark YAML.
- Synthesizes a deterministic `metrics.json` per `(plugin, scenario, seed)`
  using the registry fields as inputs (so the same inputs always produce the
  same numbers).
- Writes the full artifact contract (`metrics.json`, `summary.csv`,
  `report.html`, `report.md`, `run.md`) under `--output-dir`.

What it does **not** do:

- It never imports ROS modules. `nav2_playground_eval.runner` keeps the ROS
  imports lazy so `pip install -e` and `pytest` work on machines without
  `/opt/ros/jazzy`.
- It does not catch runtime bugs in launch files, plugins, params overlays,
  TF wiring, or Nav2 lifecycle. Treat metadata mode as a *schema* and
  *artifact-contract* test, not a behavior test.

Use it when:

- You want a fast PR-blockable signal that the manifest, scenario, benchmark,
  and report pipeline are consistent.
- You are iterating on report content or aggregate computation and just need
  shaped data.
- You are running on a machine or CI image without ROS.

Examples:

```bash
make smoke
make bench BENCHMARK=planner_basic PLUGIN=builtin_navfn_rpp
make report   # re-render report.html / run.md from results/latest/metrics.json
```

## ROS Mode (`--execution-mode ros`)

What it does:

- Sources `/opt/ros/jazzy/setup.bash` and the local overlay
  (`.local/ros-overlay/setup.bash` if present), then `install/setup.bash`.
- Generates a per-run Nav2 params file (`nav2_params.generated.yaml`) using
  the scenario's `map.path` and the plugin's params overlay.
- Launches the scenario's `sim.launch_package` / `sim.launch_file` in its own
  process group, waits for Nav2 lifecycle to reach active, then drives the
  task through `nav2_simple_commander`.
- Captures the action result, odom samples, and `cmd_vel` to compute the
  measured metrics in the same schema as metadata mode.
- Always writes `metrics.json` (even on failure) with an `error_code` from
  the taxonomy in `docs/known_failure_modes.md`.
- Stops the launch process group on success, failure, timeout, and exception,
  and warns if repo-owned processes remain after teardown.

Use it when:

- You want to compare plugins as Nav2 actually runs them.
- You are regenerating baseline artifacts.
- You are debugging a plugin, params overlay, scenario, or launch file.

Examples:

```bash
make smoke-ros
make bench-ros BENCHMARK=planner_basic PLUGIN=builtin_navfn_rpp
```

See [`smoke_ros.md`](smoke_ros.md) for the prerequisites and end-to-end
runbook, and [`known_failure_modes.md`](known_failure_modes.md) when a run
exits non-zero or leaves residual processes.

## Recommended Order

1. `make validate` — schema must pass first.
2. `make smoke` — confirm the artifact contract.
3. `make smoke-ros` — confirm the same scenario through real Nav2.
4. `make bench` / `make bench-ros` — widen to the benchmark matrix.

If step 3 fails but steps 1–2 pass, the bug is almost always in the launch
file, params overlay, plugin code, or environment — not in the runner's
metadata layer.
