# Adding A Benchmark

A benchmark is a *scenario matrix*: which plugins to run, on which scenarios,
with which seeds, under which execution constraints, and with which CI gates.
Adding one means writing one YAML file under `benchmarks/` and registering it
in `registry/benchmarks.yaml`.

The runner does not care how many benchmarks exist; keep them small and
purpose-built rather than building one mega-matrix.

## Files To Touch

- `benchmarks/<id>.yaml` — the benchmark definition.
- `registry/benchmarks.yaml` — registry entry pointing at the file.

That is it. Do not edit `nav2_playground_eval/runner.py` to add a benchmark.

## Required Fields

```yaml
schema_version: 1
id: <unique benchmark id; matches the file stem>
description: "<one-line human summary>"
command: "<the exact make/nav2pg command users should run>"

plugins:
  include:
    - <plugin id from registry/plugins.yaml>
    - ...

scenarios:
  include:
    - <scenario id from registry/scenarios.yaml>
    - ...

seeds:
  - 0
  - 1

execution:
  simulator: loopback     # or gazebo (nightly only today)
  timeout_s: 60           # per-run wall-clock cap
  repetitions: 1

outputs:
  write_rosbag: false
  write_report_html: true
  write_summary_csv: true

gates:
  ci:
    require_no_crash: true
    require_metrics_schema_valid: true
    require_success_for:
      - <plugin id that MUST succeed for this benchmark to pass CI>
```

`make validate` cross-checks every `plugins.include` and `scenarios.include`
entry against the registry, so unknown ids fail fast.

## Registry Entry

Append to `registry/benchmarks.yaml`:

```yaml
benchmarks:
  - id: <id>
    path: benchmarks/<id>.yaml
    ci_role: <pr_required | planner_pr_required | controller_pr_required | nightly_only>
```

`ci_role` is advisory metadata for the CI workflow files; it does not change
the runner's behavior.

## Worked Example: The Smoke Benchmark

`benchmarks/smoke.yaml` is the minimal shape that exercises one plugin on one
scenario with one seed. Copy it as a starting point for new benchmarks:

```yaml
schema_version: 1
id: smoke
description: "Fast metadata and loopback smoke path for plugin discovery and artifact generation."
command: "make smoke PLUGIN=builtin_navfn_rpp"

plugins:
  include:
    - builtin_navfn_rpp

scenarios:
  include:
    - static/empty_room_goal

seeds: [0]

execution:
  simulator: loopback
  timeout_s: 60
  repetitions: 1

outputs:
  write_rosbag: false
  write_report_html: true
  write_summary_csv: true

gates:
  ci:
    require_no_crash: true
    require_metrics_schema_valid: true
    require_success_for:
      - builtin_navfn_rpp
```

`benchmarks/planner_basic.yaml` is the next shape up: three plugins × two
scenarios × three seeds, still under a 90-second per-run timeout. Use it as a
template when you want a small but meaningful comparison matrix.

## Run And Verify

```bash
make validate                                          # catches typos
make bench BENCHMARK=<id> PLUGIN=<plugin>              # metadata mode
make bench-ros BENCHMARK=<id> PLUGIN=<plugin>          # real ROS execution
make report                                            # rebuild report.html / run.md
```

The runner writes `results/latest/`:

```text
results/latest/
  metrics.json
  summary.csv
  report.html
  report.md
  run.md
```

ROS mode additionally writes one `runs/<plugin>__<scenario>__seed<n>/`
subdirectory per run with `metrics.json`, `nav2_params.generated.yaml`, and
`launch.log`. See [`execution_modes.md`](execution_modes.md) for the
metadata-vs-ROS trade-off.

## Gate Discipline

PR gates should be **strict** on:

- build
- launch
- no crash
- metrics schema validity
- baseline plugin success (`require_success_for`)

PR gates should be **soft** on time-to-goal, path length, smoothness, and
recovery count. Numbers are reported for comparison, not used as hard
pass/fail thresholds until baseline distributions are well understood.
Interesting failures are research signal — preserve them in the artifacts
instead of hiding them.
