# nav2_pg_straightline_planner

Educational `nav2_core::GlobalPlanner` plugin that returns an interpolated
straight line between start and goal.

It is intentionally simple. It should pass empty-room smoke runs and perform
poorly in obstacle-heavy scenarios.

## Expected behavior

- `static/empty_room_goal`: succeeds; the straight path is collision-free, so
  the controller finishes within the scenario `runtime.timeout_s` window.
- `static/maze_small_goal`: fails (`metadata_expected_failure` in metadata
  mode, or controller `aborted` / collision in ROS mode); the planner refuses
  to deviate around walls.
- `static/narrow_corridor_goal`: fails for the same reason whenever start →
  goal cuts through a wall; succeeds when both endpoints lie inside the same
  open corridor.

The baseline artifacts under `results/baselines/builtin_navfn_rpp/` show the
target metrics this plugin is intentionally *not* expected to match.

## Parameters

| Name | Default | Description |
| --- | --- | --- |
| `interpolation_resolution` | `0.05` | Distance between sampled path points, in metres. Lower values produce smoother controller tracking at higher CPU cost. |

## Run

```bash
make bench BENCHMARK=planner_basic PLUGIN=pg_straightline_planner
```

## Known limitations

- Does not inspect the costmap; obstacles will not deflect the path.
- Does not avoid obstacles; expect controller-side failures on `maze_*`.
- Exists as a copy source for planner contributors, not as a competitive
  method. See `tools/templates/planner_plugin` for the canonical template.
