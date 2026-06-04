# Contributing

nav2-playground accepts incremental contributions. A useful contribution may be
an idea card, a plugin prototype, a benchmarkable implementation, a scenario, a
metric, documentation, or a failure note.

## Contribution Levels

- Level 0: idea card with paper summary and expected Nav2 plugin type.
- Level 1: prototype that builds and smoke-runs.
- Level 2: benchmarkable plugin with generated metrics.
- Level 3: approximate reproduction of paper claims.
- Level 4: maintained plugin across multiple ROS/Nav2 versions.

## Pull Request Checklist

- [ ] Added or updated `manifest.yaml`.
- [ ] Added README with one-command run.
- [ ] Added params overlay.
- [ ] Added or selected benchmark.
- [ ] Ran `make build`.
- [ ] Ran `make smoke`.
- [ ] Attached `metrics.json` or `summary.csv`.
- [ ] Documented limitations honestly.

## PR Title Examples

- `[planner] Add RRT* global planner prototype`
- `[controller] Add diffusion policy controller adapter stub`
- `[scenario] Add narrow doorway static benchmark`
- `[metric] Add cmd_vel smoothness metric`

