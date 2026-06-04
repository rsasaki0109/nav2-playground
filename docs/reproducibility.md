# Reproducibility

A run in this repo is reproducible when another person, on another machine,
can regenerate equivalent artifacts from the inputs alone.

## What Defines A Run

A `(plugin, scenario, benchmark, seed, execution_mode)` tuple, plus the
commit at which it was generated. The runner records the first four in
`metrics.json` under the `run` block; the fifth (`execution_mode`) is
recorded both there and as a column in `summary.csv`. Capture the commit
hash in the PR or commit message — the runner does not stamp it.

## Required Inputs

Every benchmarkable contribution should include:

- `manifest.yaml` for the plugin (declares params overlay, ROS package,
  status).
- `config/default.yaml` (or an explicit params overlay path in the
  manifest).
- A scenario id from `registry/scenarios.yaml`.
- A benchmark id from `registry/benchmarks.yaml`.
- The exact `make` command (the benchmark YAML's `command` field is the
  canonical one).
- README assumptions and honest limitations.

## Expected Outputs

```bash
make smoke
make bench BENCHMARK=planner_basic PLUGIN=builtin_navfn_rpp
make report
```

Local artifacts land in `results/latest/`:

```text
results/latest/
  metrics.json
  summary.csv
  report.html
  report.md
  run.md
  runs/        # ROS mode only: per-run launch.log + nav2_params.generated.yaml
```

Baseline artifacts that are intentionally versioned live under
`results/baselines/<plugin>/<benchmark>/` and are regenerated via
`make baselines`.

## Comparing Two Runs

Two runs are directly comparable when:

- They share the same `scenario_id`, `benchmark_id`, and `execution_mode`.
- They use plugins whose manifests pin equivalent params overlay paths.
- They were generated on commits that did not change `runner.py` /
  `ros_runner.py` between them (otherwise note the bracketing commits).

Cross-mode comparisons (`metadata` vs `ros`) are useful for sanity-checking
the artifact pipeline, *not* for comparing plugin behavior — see
[`execution_modes.md`](execution_modes.md) and the per-mode notes in
[`metric_definitions.md`](metric_definitions.md).

Use `summary.csv` for cross-run analysis: it carries `execution_mode` and
`started_at` so spreadsheet/notebook joins work without re-reading
`metrics.json`.

## Determinism Notes

- Metadata mode is fully deterministic for a given
  `(plugin, scenario, seed)`; the same inputs always produce the same
  numbers.
- ROS mode is *not* fully deterministic. Even with a fixed scenario and
  seed, ROS clock skew, plugin internals, and TF buffer timing can move
  metrics. Run multiple seeds and report the distribution rather than a
  single number.
- The `seed` field is consumed by seed-aware metric proxies (e.g.
  `cmd_vel_smoothness` in metadata mode) and by plugins that expose a seed
  parameter. It does not seed Nav2 itself.

## When Reproducibility Breaks

If a downstream user cannot reproduce your numbers, the first three things
to check are usually:

1. `execution_mode` mismatch between runs.
2. Plugin params overlay drift (a change to `config/default.yaml` since the
   baseline was generated).
3. ROS environment differences — system Nav2 version, `.local/ros-overlay`
   contents, or a different `ROS_DOMAIN_ID` colliding with another process.

Capture these in the PR or issue when filing a reproduction problem.
