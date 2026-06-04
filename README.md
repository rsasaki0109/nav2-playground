# nav2-playground

Run navigation papers, not just read them.

nav2-playground is a simulation-first experimentation repository for Nav2 plugins:
global planners, controllers, recovery behaviors, semantic layers, learned policies,
and future VLM / world-model navigation modules.

It is not a production navigation framework. It is a shared playground for integration,
evaluation, reproducibility, and fast comparison.

## Design Center

A paper is not implemented until it can be launched, benchmarked, reproduced,
visualized, and compared through Nav2.

The value unit in this repo is:

```text
paper / idea
  + Nav2-compatible plugin
  + minimal runnable config
  + scenario
  + benchmark result
  + reproducible command
  + README explaining assumptions
```

## What This Repo Is

- A Nav2-first experimentation layer for plugins and benchmark artifacts.
- A contributor-friendly lab notebook for navigation research.
- A place to compare planners, controllers, costmap layers, behaviors, and BT nodes
  through shared scenarios and metrics.

## What This Repo Is Not

- Not a replacement for Nav2.
- Not a new navigation server or simulator SDK.
- Not a production robot stack.
- Not a place for large model weights or hidden local dependencies.

## Quick Start

The metadata smoke path works without launching a simulator. It validates manifests,
runs the benchmark runner in metadata mode, and writes reproducible artifacts.

```bash
make setup
make build
make smoke
make bench BENCHMARK=static_basic PLUGIN=builtin_navfn_rpp
make report
```

Generated artifacts are written to:

```text
results/latest/
  metrics.json
  summary.csv
  report.html
  run.md
```

For ROS execution, source ROS 2 Jazzy and run:

```bash
make launch-loopback                                   # static/empty_room_goal (default)
make launch-loopback SCENARIO=static/maze_small_goal   # any scenario id under scenarios/
make smoke-ros
```

`launch-loopback` loads `scenarios/<id>/scenario.yaml` and forwards its map
and initial pose to `ros2 launch`, so the same launch entry point is used
by `make smoke-ros` and by interactive debugging. See
[`docs/execution_modes.md`](docs/execution_modes.md) for the metadata-vs-ROS
trade-off, [`docs/smoke_ros.md`](docs/smoke_ros.md) for the `make smoke-ros`
runbook, and [`docs/local_overlay.md`](docs/local_overlay.md) for what
`make setup` stages into `.local/ros-overlay/` when system ROS packages are
missing.

## Repository Layout

```text
src/
  nav2_playground_bringup/   # Launch, Nav2 params, maps, RViz config
  nav2_playground_eval/      # Benchmark runner, collectors, metrics, reports
  nav2_playground_viz/       # Offline render helpers
  plugins/                   # In-tree Nav2 plugin examples

registry/                    # Plugin, scenario, benchmark indexes
scenarios/                   # Launchable scenario descriptions
benchmarks/                  # Scenario matrices and gates
results/                     # Baselines and generated local artifacts
docs/                        # Contributor and architecture docs
tools/                       # Templates and validation scripts
PLAN.md                      # Current roadmap and execution plan
```

ROS packages live under `src/`. Experiment metadata lives at the repo root under
`scenarios/`, `benchmarks/`, and `registry/`.

## Common Commands

```bash
make setup
make build
make test
make smoke
make smoke-ros
make bench BENCHMARK=planner_basic PLUGIN=builtin_navfn_rpp
make bench-ros BENCHMARK=planner_basic PLUGIN=builtin_navfn_rpp
make report
make baselines
make leaderboard
make diff DIFF_CANDIDATE=results/latest
make viz VIZ_TARGET=results/latest
make list
make validate
```

The leaderboard renders `results/baselines/` as a cross-plugin metric
vector view, `make diff DIFF_CANDIDATE=<results>` produces a
baseline-vs-candidate delta view for PR review, and `make viz` renders
`trajectory.png` / `cmd_vel.png` from per-run CSVs. See
[`docs/leaderboard.md`](docs/leaderboard.md).

## Adding A Planner

Start from `tools/templates/planner_plugin`, then read `docs/adding_a_planner.md`.
The implementation should inherit `nav2_core::GlobalPlanner`, export through
`pluginlib`, include `manifest.yaml`, and provide a one-command benchmark.

## Adding A Controller

Start from `tools/templates/controller_plugin`, then read `docs/adding_a_controller.md`.
The implementation should inherit `nav2_core::Controller`, export through
`pluginlib`, include `manifest.yaml`, and provide a one-command benchmark.

## MVP Scope

- Target ROS: ROS 2 Jazzy on Ubuntu 24.04.
- Primary simulator: `nav2_loopback_sim`.
- Optional simulator: Gazebo Sim for nightly runs.
- Initial plugin types: global planner and controller.

The initial goal is comparability, not perfect paper reproduction.
