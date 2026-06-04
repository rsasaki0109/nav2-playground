# Adding A Planner

This document is the contributor-facing companion to
`tools/templates/planner_plugin/README.md`. Refer to that template README for
the exact `cp` / `sed` / `git mv` recipe; this file collects the surrounding
expectations and the registry/benchmark wiring.

## Starting point

Start from `tools/templates/planner_plugin` (preferred, comes with a working
`CMakeLists.txt` and minimal pluginlib export) or copy
`src/plugins/planners/nav2_pg_straightline_planner` if you want a slightly
larger working example.

## Required interface

- Inherit `nav2_core::GlobalPlanner`.
- Implement `configure`, `cleanup`, `activate`, `deactivate`, and `createPlan`.
- Export the class with `pluginlib` (`pluginlib_export_plugin_description_file`
  in `CMakeLists.txt` + a `plugin.xml`).

## Required files

- `package.xml`, `CMakeLists.txt`
- `plugin.xml`
- `manifest.yaml`
- `config/default.yaml`
- `include/<pkg>/<class>.hpp` and `src/<class>.cpp`
- `README.md` with the exact run command, expected behaviour per scenario,
  and honest limitations

## Registry + benchmark wiring

After your package builds, add it to `registry/plugins.yaml`:

```yaml
- id: pg_foo
  kind: planner
  status: prototype
  ros_package: nav2_pg_foo
  manifest: src/plugins/planners/nav2_pg_foo/manifest.yaml
  nav2:
    base_class: nav2_core::GlobalPlanner
    plugin_class: nav2_pg_foo::FooPlanner
    params_overlay: src/plugins/planners/nav2_pg_foo/config/default.yaml
  benchmarks:
    smoke: [smoke]
    recommended: [planner_basic]
```

Then add your `id` to `benchmarks/planner_basic.yaml` under
`plugins.include` (and optionally `smoke.yaml` for fast PR gating).

## Validation

```bash
make validate            # registry + manifest + scenario refs
make build               # colcon build
make check-plugins       # pluginlib + plugin.xml + install/ share consistency
make bench BENCHMARK=planner_basic PLUGIN=pg_foo
make bench-ros BENCHMARK=planner_basic PLUGIN=pg_foo   # after make smoke-ros is green
```

Each command should pass before opening the PR.

## Troubleshooting the rename

If `colcon build` fails immediately after running the recipe, two common
causes are:

- `CMake Error: Cannot find source file: src/my_planner.cpp` — the
  `grep -RIl 'my_planner'` sed step was skipped. Re-run it; the recipe
  in the template README runs it before the `git mv` so CMakeLists picks
  up the renamed source file.
- `fatal error: nav2_pg_xx/my_planner.hpp: No such file` — same root
  cause; the `.cpp` `#include` still points at the old filename. Run the
  `my_planner` sed step and rebuild.

Both gaps were observed during the recipe walkthrough on
2026-05-22 and are now covered by the template README.

## House rules

- Do not edit `nav2_playground_eval` unless the manifest or scenario schema is
  insufficient for at least two concrete plugins.
- Do not bypass `nav2_core::GlobalPlanner`; if you need extra interfaces,
  open an issue first.
- Document failure modes in the plugin `README.md`. Compare against
  `results/baselines/builtin_navfn_rpp/planner_basic/` so honest deltas are
  visible.
