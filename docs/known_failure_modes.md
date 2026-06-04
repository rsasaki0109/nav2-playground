# Known Failure Modes

Add entries here when a plugin, scenario, benchmark, or CI run exposes a useful
failure mode. Each entry should describe symptom, root cause, and the smallest
check that confirms it.

## Metadata Smoke Passes But ROS Launch Fails

Meaning: manifest and artifact generation are valid, but runtime bringup needs
Nav2 dependency, params, transform, lifecycle, or pluginlib debugging.

Check:

```bash
make launch-loopback                                # default scenario
make launch-loopback SCENARIO=static/maze_small_goal
ros2 pkg list | grep nav2
ros2 plugin list | grep nav2_pg
make check-plugins
```

## Plugin Not Discovered

Check:

- `plugin.xml` class name and type.
- `pluginlib_export_plugin_description_file` in `CMakeLists.txt`.
- Installed package sourced through `install/setup.bash`.
- Params overlay uses the exported plugin class string.
- `make check-plugins` reports the expected registry/plugin.xml/install state.

## Loopback First Transform Lookup Warning

Symptom: `loopback_simulator` logs `Could not transform ... map -> base_link`
shortly after launch. The warning typically clears within ~1 s once
`publish_initial_pose.py` publishes the initial pose and AMCL/loopback start
producing transforms.

Treat as non-fatal if Nav2 lifecycle reaches `Managed nodes are active` within
the launch ready window (currently `LAUNCH_READY_TIMEOUT_S = 45.0` in
`ros_runner.py`). If the warning persists past activation, suspect a wrong
`frame_id`, missing `initial_pose_publisher`, or a map_server failure to load.

## ROS Smoke Incomplete Cleanup

Symptom: After `make smoke-ros` is interrupted, `ros2 launch` /
`loopback_simulator` / `nav2_container` processes remain. Subsequent runs see
stale TF or competing lifecycle managers.

The runner now stops the launch process group with SIGINT → SIGTERM → SIGKILL
escalation and emits a `WARNING: residual repo-owned processes` line plus an
appended note in `launch.log` when residuals are still detected.

Manual cleanup:

```bash
pgrep -af 'nav2_playground_bringup|loopback_simulator|nav2_container'
kill -INT <pid>   # then -TERM, then -KILL if needed
```

## Failure-Mode Metrics

When the launch or action fails, `ros_runner.py` writes a `metrics.json`
artifact with `outcome.success = false`, `outcome.error_code` set to one of:

- `timeout` — launch ready timeout or scenario runtime timeout exceeded.
- `commander_unavailable` — `nav2_simple_commander` could not be imported.
- `missing_dependency` — required file (e.g. params overlay) missing.
- `launch_failed` — launch crashed before Nav2 reached active.
- `exception` — unexpected Python exception; see `outcome.message`.
- `goal_rejected` — server rejected the goal.
- `<task_result>` — Nav2 NavigateToPose terminal state other than SUCCEEDED.

`outcome.message` carries the original exception text when present. Always
check `results/latest/runs/*/launch.log` for the underlying ROS logs before
filing a fix.

## Loopback Final Pose Frame Mismatch (Fixed 2026-05-22)

Earlier behaviour: `make smoke-ros` reported `final_position_error_m` of
~1.5 m and `final_yaw_error_rad` of ~1 rad against
`xy_goal_tolerance: 0.25` / `yaw_goal_tolerance: 0.25`, despite
`outcome.success = true` and a clean `Goal succeeded`.

Root cause: the runner subscribed to `/odom` (published in the `odom`
frame) but compared the captured pose against the goal in the `map`
frame. With non-zero initial pose or accumulated AMCL/loopback `map ->
odom` adjustment, the two frames drift apart and the comparison
overstates the error.

Fix: `_navigate_with_simple_commander` in `ros_runner.py` now also tracks
`last_feedback_pose` from `BasicNavigator.getFeedback().current_pose`,
which is published in the `map` frame. `final_position_error_m` /
`final_yaw_error_rad` are now computed from that map-frame pose, falling
back to the odom sample only when feedback was never received.

If the metrics drift back above tolerance after a Nav2 upgrade, recheck:

```bash
grep 'Goal succeeded' results/latest/runs/*/launch.log
grep 'xy_goal_tolerance\|yaw_goal_tolerance' results/latest/runs/*/nav2_params.generated.yaml
```

A residual yaw delta of a few tenths of a radian is expected for the
RPP-family controllers, which terminate when `xy_goal_tolerance` is met
and accept a yaw delta up to `yaw_goal_tolerance` without further
re-orientation.

## Baseline Plugin Status (M3, as of 2026-05-22)

After the 2026-05-22 overlay pass on `static/empty_room_goal` via
`nav2_loopback_sim`:

| Plugin | Outcome | Notes |
| --- | --- | --- |
| `builtin_navfn_rpp` | success | clean run, `final_position_error_m ≈ 0.24` |
| `pg_straightline_planner` | success | clean run, `final_position_error_m ≈ 0.25` |
| `builtin_smac2d_rpp` | success | `final_position_error_m ≈ 0.32`, no recoveries |
| `builtin_theta_star_dwb` | success | requires explicit `FollowPath.critics` plus DWB velocity / sample params in the overlay (added 2026-05-22) |
| `builtin_smac2d_mppi` | success | requires full MPPI critics block in the overlay; default base config leaves MPPI under-parameterised and the robot creeps at ~0.065 m/s |
| `pg_pure_pursuit_controller` | timeout (intentional) | see "Educational PurePursuit Convergence Limit" below |

The runner reports each case honestly via `outcome.success` /
`outcome.error_code`; do not bypass the runner if a plugin regresses.

## Educational PurePursuit Convergence Limit

`pg_pure_pursuit_controller` is an *educational* baseline (kind:
`educational_prototype`). Its controller is a one-screen pursuit-only
implementation: it reads `desired_linear_vel`, `lookahead_dist`,
`max_angular_vel`, picks the first plan pose beyond the lookahead, and
issues a P-controlled heading correction. It has no goal-stop logic,
no rotate-to-heading mode, no path smoothing, and no velocity
regulation.

Empirically on `static/empty_room_goal` this means the controller orbits
the goal: with `desired_linear_vel: 0.25` and `max_angular_vel: 1.2`
the turning radius is ~0.2 m, the robot circles within 1–3 m of the
goal, and `nav2_controller::SimpleProgressChecker` fires the
"Failed to make progress" abort every 10 s until the scenario times
out.

This is the expected outcome for the plugin as written. A meaningful
fix is a source-level enhancement (goal-stop window + rotate-to-heading
+ velocity regulation), which belongs to a dedicated educational task
rather than to overlay tuning. Until that lands:

- Treat `pg_pure_pursuit_controller` ROS-mode runs as expected
  `outcome.error_code == "timeout"`.
- Do not gate the smoke benchmark on its success.
- The metadata-mode result still exercises the metric pipeline and is
  the right comparator for planner-vs-controller substitution
  experiments.

## Shutdown SIGSEGV In nav2_container

Symptom: After `Goal succeeded`, `launch.log` ends with one or more
`process has died ... exit code -11` lines from `loopback_simulator` and
`component_container_isolated`, often preceded by
`CRITICAL FAILURE: SERVER controller_server IS DOWN after not receiving a
heartbeat for 4000 ms`.

Mechanism: The runner sends SIGINT to the launch process group after it
collects the action result. The Nav2 lifecycle cleanup path under SIGINT
hits a known segfault in `component_container_isolated` during plugin
teardown. The crash happens *after* the metric capture and the
`Goal succeeded` event, so it does not affect `outcome.success`, the
metrics, or the `make smoke-ros` exit code.

Treat as non-fatal as long as `make smoke-ros` exits zero and
`pgrep -af 'nav2_playground_bringup|loopback_simulator|nav2_container'`
shows nothing after teardown.

## Local Costmap Activation Race (Auto-Retried)

Symptom: ``ros_runner`` logs
``Failed to activate local_costmap because transform from base_link to
odom did not become available before timeout`` followed by
``Failed to bring up all requested nodes. Aborting bringup`` early in
``launch.log``. ``lifecycle_manager_navigation`` never reaches
``Managed nodes are active`` so the runner times out.

Mechanism: ``nav2_lifecycle_manager`` activates ``controller_server``
(and its ``local_costmap``) with a 1-second TF wait. If
``loopback_simulator`` has not finished setting up the
``base_link -> odom`` transform yet, activation fails. The launch then
just sits there waiting for an external signal until the runner
times out.

Mitigation: ``run_ros_navigation`` now retries the launch up to two
extra times when ``_wait_for_nav2_active`` raises (either
``Failed to bring up all requested nodes`` or a plain timeout) before
returning a failure. The retry decision is bounded by the per-run
``deadline``; if there is no headroom left, the runner gives up and
records ``error_code = "timeout"`` like before. Each retry attempt
appends a ``[runner] launch attempt N failed (...); retrying`` line
to ``launch.log`` so reviewers can tell whether the final run was the
first attempt or a retry.

## PYTHONPATH Override Hides Local Overlay

Symptom: the loopback `ros2 launch` subprocess fails to find packages that are
sourced into the parent shell. Historically reproduced by completely replacing
`PYTHONPATH` instead of prepending to it.

Mitigation: the Makefile prepends to `PYTHONPATH` for `smoke-ros` /
`bench-ros`. Never replace `PYTHONPATH` wholesale when extending; always
preserve the existing value (`PYTHONPATH=our:paths:$${PYTHONPATH:-}`).
