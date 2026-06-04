# make smoke-ros

`make smoke-ros` is the one-command end-to-end check that takes the `smoke`
benchmark, launches Nav2 against the `static/empty_room_goal` scenario, drives
a `NavigateToPose` action through `nav2_simple_commander`, writes metrics, and
shuts down all child processes.

It is the gate that must be reliably green before we promote ROS-mode runs
into CI (see PLAN.md M2.5).

## Prerequisites

- ROS 2 Jazzy installed at `/opt/ros/jazzy` **or** `nav2_loopback_sim` and
  friends staged under `.local/ros-overlay` by `make setup`.
- `make build` has produced an `install/` overlay for the repo packages.
- No previous repo-owned `ros2 launch` / `loopback_simulator` /
  `nav2_container` processes are still running. Check with:

  ```bash
  pgrep -af 'nav2_playground_bringup|loopback_simulator|nav2_container'
  ```

## Running It

Defaults (uses `smoke` benchmark with `builtin_navfn_rpp`):

```bash
make smoke-ros
```

Override the domain to avoid colliding with other ROS sessions on the LAN:

```bash
make smoke-ros ROS_DOMAIN_ID=79
```

Pick a different plugin:

```bash
make smoke-ros PLUGIN=builtin_smac2d_rpp
```

The Makefile target sources ROS, sources the local overlay if present,
sources `install/setup.bash`, then runs:

```bash
nav2pg bench --benchmark smoke --plugin <PLUGIN> \
  --output-dir results/latest --execution-mode ros
```

## What Should Appear

On success, `results/latest/` contains the full artifact contract:

```text
results/latest/
  metrics.json
  summary.csv
  report.html
  report.md
  run.md
  runs/
    <plugin>__static_empty_room_goal__seed0/
      metrics.json
      nav2_params.generated.yaml
      launch.log
```

`results/latest/metrics.json` should have `"execution_mode": "ros"` and at
least one run with `success: true`.

After the command exits, `pgrep -af 'nav2_playground_bringup|loopback_simulator|nav2_container'`
should print nothing. If it does, the runner already logged a
`WARNING: residual repo-owned processes` line on stdout and appended a note
to `launch.log` — clean those processes up with `kill -INT`/`-TERM`/`-KILL`
before the next run.

## When It Fails

The runner writes `metrics.json` even on failure, with an `error_code` from
the taxonomy in [`known_failure_modes.md`](known_failure_modes.md). Default
debug flow:

1. `cat results/latest/runs/*/metrics.json | jq .outcome` — read
   `error_code` and `message`.
2. `tail -n 200 results/latest/runs/*/launch.log` — find the first ROS
   ERROR or stack trace.
3. If `error_code` is `launch_failed`, also try
   `make launch-loopback SCENARIO=static/empty_room_goal` interactively to
   reproduce the launch without the runner harness in the way.
4. If a new failure shape appears, append it to
   [`known_failure_modes.md`](known_failure_modes.md) so the next debugger
   does not relearn it.

## Why Not Just `make smoke`?

`make smoke` (metadata mode) does **not** launch Nav2. It only verifies the
artifact contract and registry/scenario/benchmark consistency. See
[`execution_modes.md`](execution_modes.md) for the trade-offs and pick the
mode that matches the feedback you need.
