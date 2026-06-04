# Adding A Controller

This document is the contributor-facing companion to
`tools/templates/controller_plugin/README.md`. Refer to that template README
for the exact `cp` / `sed` / `git mv` recipe; this file collects the
surrounding expectations and the registry/benchmark wiring.

## Starting point

Start from `tools/templates/controller_plugin` (preferred, comes with a
working `CMakeLists.txt` and minimal pluginlib export) or copy
`src/plugins/controllers/nav2_pg_pure_pursuit_controller` if you want a
slightly larger working example.

## Required interface

- Inherit `nav2_core::Controller`.
- Implement `configure`, `cleanup`, `activate`, `deactivate`, `setPlan`,
  `computeVelocityCommands`, and `setSpeedLimit`.
- Export the class with `pluginlib`.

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
- id: pg_bar
  kind: controller
  status: prototype
  ros_package: nav2_pg_bar
  manifest: src/plugins/controllers/nav2_pg_bar/manifest.yaml
  nav2:
    base_class: nav2_core::Controller
    plugin_class: nav2_pg_bar::BarController
    params_overlay: src/plugins/controllers/nav2_pg_bar/config/default.yaml
  benchmarks:
    smoke: [smoke]
    recommended: [controller_basic]
```

Then add your `id` to `benchmarks/controller_basic.yaml` under
`plugins.include` (and optionally `smoke.yaml` for fast PR gating).

## Validation

```bash
make validate
make build
make check-plugins
make bench BENCHMARK=controller_basic PLUGIN=pg_bar
make bench-ros BENCHMARK=controller_basic PLUGIN=pg_bar   # after make smoke-ros is green
```

Each command should pass before opening the PR.

## Troubleshooting the rename

If `colcon build` fails immediately after running the recipe, two common
causes are:

- `CMake Error: Cannot find source file: src/my_controller.cpp` — the
  `grep -RIl 'my_controller'` sed step was skipped. Re-run it before the
  `git mv` so CMakeLists picks up the renamed source file.
- `fatal error: nav2_pg_xx/my_controller.hpp: No such file` — same root
  cause; the `.cpp` `#include` still points at the old filename. Run the
  `my_controller` sed step and rebuild.

Both gaps were observed during the recipe walkthrough on
2026-05-22 and are now covered by the template README.

## House rules

- Do not edit `nav2_playground_eval` unless the manifest or scenario schema is
  insufficient for at least two concrete plugins.
- Do not bypass `nav2_core::Controller`. If you need extra plumbing, open an
  issue first.
- Keep controller assumptions explicit, especially robot model, velocity
  limits, sensor assumptions, and frame assumptions.
- Compare against `results/baselines/builtin_smac2d_mppi/controller_basic/`
  so honest deltas in smoothness and time are visible.
