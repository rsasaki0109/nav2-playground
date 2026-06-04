# nav2_playground_eval

Python benchmark runner, metrics helpers, and report generator.

CLI examples:

```bash
nav2pg list plugins
nav2pg validate
nav2pg run --plugin builtin_navfn_rpp --scenario static/empty_room_goal
nav2pg bench --benchmark planner_basic --plugin builtin_navfn_rpp
nav2pg report results/latest
```

MVP includes a `metadata` execution mode that validates the experiment contract
and writes artifacts without starting ROS. A future runner mode should launch
Nav2, use Simple Commander, collect topics, and compute the same metrics schema.

