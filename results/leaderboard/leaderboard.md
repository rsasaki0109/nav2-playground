# Leaderboard

Cross-baseline comparison generated from `metrics.json` batch artifacts.
Source: `results/baselines` (102 runs across 6 plugins and 4 scenarios).

This is a metric vector view; the project deliberately does not assign a
single scalar score. Plugins are ordered by success rate, then by mean
time-to-goal as a tiebreaker.

## Per-plugin aggregates

| Plugin | Runs | Success rate | Mean time (s) | Mean distance (m) | Mean final error (m) | Mean smoothness |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `builtin_smac2d_mppi` | 10 | 1.00 (10/10) | 12.499 | 4.516 | 0.183 | 0.2310 |
| `builtin_navfn_rpp` | 29 | 0.97 (28/29) | 15.187 | 4.126 | 0.099 | 0.3340 |
| `builtin_smac2d_rpp` | 22 | 0.95 (21/22) | 14.135 | 3.747 | 0.309 | 0.3060 |
| `builtin_theta_star_dwb` | 22 | 0.91 (20/22) | 12.414 | 3.925 | 0.548 | 0.3030 |
| `pg_pure_pursuit_controller` | 8 | 0.88 (7/8) | 17.329 | 4.320 | 0.430 | 0.4500 |
| `pg_straightline_planner` | 11 | 0.73 (8/11) | 11.523 | 3.210 | 1.327 | 0.2710 |

## Per-scenario success rate

| Plugin \ Scenario | `static/empty_room_goal` | `static/maze_small_goal` | `static/multi_goal_patrol` | `static/narrow_corridor_goal` |
| --- | ---: | ---: | ---: | ---: |
| `builtin_smac2d_mppi` | 1.00 (4/4) | — | 1.00 (3/3) | 1.00 (3/3) |
| `builtin_navfn_rpp` | 1.00 (11/11) | 1.00 (7/7) | 1.00 (4/4) | 0.86 (6/7) |
| `builtin_smac2d_rpp` | 1.00 (10/10) | 1.00 (7/7) | 1.00 (1/1) | 0.75 (3/4) |
| `builtin_theta_star_dwb` | 1.00 (10/10) | 0.86 (6/7) | 1.00 (1/1) | 0.75 (3/4) |
| `pg_pure_pursuit_controller` | 0.50 (1/2) | — | 1.00 (3/3) | 1.00 (3/3) |
| `pg_straightline_planner` | 1.00 (8/8) | 0.00 (0/3) | — | — |

## Per-scenario mean time-to-goal (seconds)

| Plugin \ Scenario | `static/empty_room_goal` | `static/maze_small_goal` | `static/multi_goal_patrol` | `static/narrow_corridor_goal` |
| --- | ---: | ---: | ---: | ---: |
| `builtin_smac2d_mppi` | 11.962 | — | 11.429 | 14.286 |
| `builtin_navfn_rpp` | 10.189 | 17.380 | 15.090 | 20.906 |
| `builtin_smac2d_rpp` | 8.943 | 17.594 | 21.832 | 19.138 |
| `builtin_theta_star_dwb` | 10.969 | 12.790 | 23.808 | 12.523 |
| `pg_pure_pursuit_controller` | 15.317 | — | 16.000 | 20.000 |
| `pg_straightline_planner` | 10.254 | 14.907 | — | — |

## Per-scenario mean final position error (meters)

| Plugin \ Scenario | `static/empty_room_goal` | `static/maze_small_goal` | `static/multi_goal_patrol` | `static/narrow_corridor_goal` |
| --- | ---: | ---: | ---: | ---: |
| `builtin_smac2d_mppi` | 0.382 | — | 0.050 | 0.050 |
| `builtin_navfn_rpp` | 0.119 | 0.078 | 0.098 | 0.090 |
| `builtin_smac2d_rpp` | 0.164 | 0.054 | 0.208 | 1.144 |
| `builtin_theta_star_dwb` | 0.186 | 0.682 | 0.281 | 1.288 |
| `pg_pure_pursuit_controller` | 1.572 | — | 0.050 | 0.050 |
| `pg_straightline_planner` | 0.147 | 4.472 | — | — |

## Sources

- `results/baselines/builtin_navfn_rpp/controller_basic/metrics.json`
- `results/baselines/builtin_navfn_rpp/planner_basic/metrics.json`
- `results/baselines/builtin_navfn_rpp/smoke/metrics.json`
- `results/baselines/builtin_navfn_rpp/smoke_ros/metrics.json`
- `results/baselines/builtin_navfn_rpp/smoke_ros_maze_small_goal/metrics.json`
- `results/baselines/builtin_navfn_rpp/smoke_ros_multi_goal_patrol/metrics.json`
- `results/baselines/builtin_navfn_rpp/smoke_ros_multiseed/metrics.json`
- `results/baselines/builtin_navfn_rpp/smoke_ros_narrow_corridor_goal/metrics.json`
- `results/baselines/builtin_navfn_rpp/static_basic/metrics.json`
- `results/baselines/builtin_smac2d_mppi/controller_basic/metrics.json`
- `results/baselines/builtin_smac2d_mppi/smoke_ros/metrics.json`
- `results/baselines/builtin_smac2d_mppi/smoke_ros_multiseed/metrics.json`
- `results/baselines/builtin_smac2d_rpp/planner_basic/metrics.json`
- `results/baselines/builtin_smac2d_rpp/smoke_ros/metrics.json`
- `results/baselines/builtin_smac2d_rpp/smoke_ros_maze_small_goal/metrics.json`
- `results/baselines/builtin_smac2d_rpp/smoke_ros_multi_goal_patrol/metrics.json`
- `results/baselines/builtin_smac2d_rpp/smoke_ros_multiseed/metrics.json`
- `results/baselines/builtin_smac2d_rpp/smoke_ros_narrow_corridor_goal/metrics.json`
- `results/baselines/builtin_smac2d_rpp/static_basic/metrics.json`
- `results/baselines/builtin_theta_star_dwb/planner_basic/metrics.json`
- `results/baselines/builtin_theta_star_dwb/smoke_ros/metrics.json`
- `results/baselines/builtin_theta_star_dwb/smoke_ros_maze_small_goal/metrics.json`
- `results/baselines/builtin_theta_star_dwb/smoke_ros_multi_goal_patrol/metrics.json`
- `results/baselines/builtin_theta_star_dwb/smoke_ros_multiseed/metrics.json`
- `results/baselines/builtin_theta_star_dwb/smoke_ros_narrow_corridor_goal/metrics.json`
- `results/baselines/builtin_theta_star_dwb/static_basic/metrics.json`
- `results/baselines/pg_pure_pursuit_controller/controller_basic/metrics.json`
- `results/baselines/pg_pure_pursuit_controller/smoke/metrics.json`
- `results/baselines/pg_pure_pursuit_controller/smoke_ros/metrics.json`
- `results/baselines/pg_straightline_planner/planner_basic/metrics.json`
- `results/baselines/pg_straightline_planner/smoke/metrics.json`
- `results/baselines/pg_straightline_planner/smoke_ros/metrics.json`
- `results/baselines/pg_straightline_planner/smoke_ros_multiseed/metrics.json`

Generated by `nav2pg leaderboard`.
