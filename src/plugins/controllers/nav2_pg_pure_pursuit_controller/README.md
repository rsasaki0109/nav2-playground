# nav2_pg_pure_pursuit_controller

Educational `nav2_core::Controller` plugin that tracks a path with a small
pure-pursuit rule.

## Expected behavior

- `static/empty_room_goal`: succeeds; the controller picks a lookahead point
  and drives towards it at `desired_linear_vel`.
- `static/narrow_corridor_goal`: succeeds in straight corridors; may oscillate
  near sharp bends because the controller does no costmap-aware speed
  scaling.
- `static/multi_goal_patrol`: succeeds, but `cmd_vel_smoothness` is worse than
  `builtin_smac2d_mppi` because there is no MPC-style trajectory rollout.

Compare against the MPPI baseline under
`results/baselines/builtin_smac2d_mppi/controller_basic/` for the target
smoothness and time metrics.

## Parameters

| Name | Default | Description |
| --- | --- | --- |
| `desired_linear_vel` | `0.25` | Forward linear velocity command, in m/s. |
| `lookahead_dist` | `0.6` | Distance (m) along the path to the carrot point. Higher values smooth tracking but cut corners. |
| `max_angular_vel` | `1.2` | Saturation on the commanded angular velocity, in rad/s. |

## Run

```bash
make bench BENCHMARK=controller_basic PLUGIN=pg_pure_pursuit_controller
```

## Known limitations

- No collision-aware trajectory rollout.
- No path pruning beyond selecting a lookahead point.
- No deceleration near goal — the goal-reach behaviour relies on Nav2's
  `goal_checker` rather than internal velocity ramping.
- Exists as a copy source for controller contributors, not as a competitive
  method. See `tools/templates/controller_plugin` for the canonical template.
