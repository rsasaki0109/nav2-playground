# Leaderboard

The leaderboard is a cross-baseline comparison view, not a single scalar
ranking. It exists so that contributors and reviewers can see
plugin x scenario behaviour at a glance without re-running every
benchmark.

## What it shows

Three tables, all keyed by the same plugin order:

1. Per-plugin aggregates — success rate, mean time, mean distance, mean
   final position error, mean smoothness across every batch under the
   source tree.
2. Per-scenario success rate matrix.
3. Per-scenario mean time-to-goal matrix.
4. Per-scenario mean final position error matrix.

Plugin order is `(success_rate desc, mean_time_to_goal asc, plugin_id)` —
a soft tiebreaker, *not* a published score. Add or look at additional
metric columns when comparing controllers vs. planners vs. educational
prototypes; the MVP intentionally does not collapse the metric vector
into one number (see "Risk: Metrics become misleading" in `PLAN.md`).

## Source layout

By default `nav2pg leaderboard` walks `results/baselines/` for any
batch-level `metrics.json` and ingests its `runs[]` block. The expected
layout is:

```text
results/baselines/
  <plugin_id>/
    <benchmark_id>/
      metrics.json   # batch artifact, written by `nav2pg bench`
      runs/...       # per-run files, ignored by the leaderboard
```

`make baselines` regenerates the tree via
`tools/scripts/regenerate_baselines.sh`. The script runs metadata-mode
sweeps for each builtin + educational plugin against its recommended
benchmarks, so the leaderboard always has something to render even
without ROS installed.

## Usage

```bash
make baselines           # refresh results/baselines/
make leaderboard         # write results/leaderboard/leaderboard.{md,html}
```

To compare a fresh batch against the baselines:

```bash
PYTHONPATH=src/nav2_playground_eval:src/nav2_playground_viz \
  python3 -m nav2_playground_eval.cli leaderboard \
    --source-dir results/my_sweep \
    --output-dir results/my_sweep/leaderboard
```

The CLI prints how many runs and how many batches were ingested:

```text
Wrote leaderboard.md and leaderboard.html to results/leaderboard
  (72 runs from 13 batches under results/baselines)
```

## Metadata vs. ROS mode entries

The leaderboard does not separate metadata-mode and ROS-mode entries;
the metric vector is the same shape in both. Read
[`execution_modes.md`](execution_modes.md) before comparing across modes:

- Metadata mode synthesizes deterministic per-plugin metrics, so all
  baselines succeed even when the corresponding ROS run would fail (e.g.
  `pg_straightline_planner` on `static/maze_small_goal`, which the
  metadata runner flags as a failure via path-feasibility checks but
  most other plugins pass trivially).
- ROS mode reflects actual loopback Nav2 behaviour. Promote ROS-mode
  batches into `results/baselines/<plugin>/<benchmark>/` by hand once
  they are stable; do not regenerate them from `make baselines`.

## Promoting a ROS-mode batch

Use `tools/scripts/promote_baseline.sh` to copy a freshly-run batch
into the baselines tree. The destination is *replaced* (not merged) so
the leaderboard always reflects the latest promoted snapshot for that
plugin/benchmark pair.

```bash
# After a clean ROS run lands in results/latest/
make smoke-ros PLUGIN=builtin_navfn_rpp
tools/scripts/promote_baseline.sh builtin_navfn_rpp smoke_ros results/latest
make leaderboard
```

Conventional benchmark IDs to use for the second argument:

- `smoke_ros` — one ROS-mode smoke run per plugin
- `planner_basic_ros` / `controller_basic_ros` — multi-scenario sweeps
- the metadata `make baselines` rows continue to live at `<plugin>/smoke`
  etc., so a ROS sweep does not overwrite the metadata snapshot.

Each row in the leaderboard shows the metric vector for the most recent
promoted batch; switch through different benchmark IDs to keep
metadata-mode and ROS-mode baselines side by side.

## Diffing a PR against baselines

`nav2pg diff` (or `make diff`) takes a baseline tree and a candidate
tree and emits `diff.md` / `diff.html` with per-(plugin, scenario)
deltas, regression flags, and lists of pairs that exist in only one
side. This is the day-to-day PR review surface for the leaderboard:

```bash
# Run a sweep against the PR branch.
make smoke-ros PLUGIN=builtin_navfn_rpp RESULTS=results/pr_sweep/builtin_navfn_rpp
# ... (more plugins as needed) ...
make diff DIFF_CANDIDATE=results/pr_sweep
```

The CLI reports a one-line summary:

```text
Wrote diff.md and diff.html to results/diff
  (paired=6, regressed=5, only_baseline=12, only_candidate=0)
```

Regression rules (informational only):

- `success_rate` — lower is regression.
- `mean_time_to_goal_s`, `mean_distance_traveled_m`,
  `mean_final_position_error_m`, `mean_cmd_vel_smoothness` — higher is
  regression.

The diff does not gate PRs. Block on schema validity and
`require_success_for` per `adding_a_benchmark.md`; use the diff as the
explanation field, not the gate.

The `smoke_loopback.yml` workflow posts the diff body as a sticky PR
comment (one per job: metadata-mode `<!-- nav2pg-diff-marker -->` and
ROS-mode `<!-- nav2pg-diff-ros-marker -->`). The comment is updated
in place on every commit, so reviewers do not need to scroll through
historical comments. Requires `pull-requests: write` permission on
the workflow (set at file scope).

### PR diff baseline source

The metadata `smoke` job pulls the baseline from **main** on PRs:

1. `actions/checkout@v4` with `fetch-depth: 0` so main is available.
2. `git worktree add /tmp/nav2pg-main origin/main` snapshots main.
3. `make baselines` runs inside the worktree, producing
   `/tmp/nav2pg-main/results/baselines/`.
4. The diff step picks that as `DIFF_BASELINE` via a `GITHUB_ENV`
   write and labels the PR comment with "main vs PR".

On push to main (no PR context) the diff falls back to in-tree
`results/baselines`, which is mostly informative for the
runner/aggregator self-test.

The ROS `smoke-ros` job keeps the in-tree baseline because main's
ROS-mode baselines are only present if a maintainer promoted them
(via `tools/scripts/promote_baseline.sh`); regenerating them in CI
would burn ~15 min of loopback time on every PR.

## Per-run visualisations

When a run captures `trajectory.csv` / `cmd_vel.csv` (ROS mode does
this automatically; metadata mode does not), `nav2pg viz <dir>` (or
`make viz VIZ_TARGET=<dir>`) walks the directory tree and writes a
`trajectory.png` and `cmd_vel.png` next to each CSV pair. The
renderer is in `nav2_playground_viz` and requires matplotlib.

```bash
make smoke-ros RESULTS=results/pr_sweep
make viz VIZ_TARGET=results/pr_sweep
```

If matplotlib is missing the command degrades to a warning and exits
zero — viz is an optional review aid, not a gate.

`make report` (or `nav2pg report`) automatically detects the per-run
PNGs and embeds them in `report.html` under a "Visualisations" section,
so re-rendering the report after `make viz` surfaces the plots without
extra wiring.

## Publishing the leaderboard

The `leaderboard_pages.yml` workflow runs on every push to `main` and
deploys `results/leaderboard/` to GitHub Pages via
`actions/deploy-pages`. To enable it:

1. In the repository settings, open **Pages** and set the source to
   **GitHub Actions**.
2. Push to `main`; the workflow regenerates baselines, renders the
   leaderboard, and publishes the HTML at the Pages URL.

The deployment is unrelated to PR gating; PR jobs continue to upload
the leaderboard as a per-run artifact.

## What the leaderboard is not

- Not a CI gate. PR gates remain `success`, `timeout`, schema validity,
  and `require_success_for` plugins per
  [`adding_a_benchmark.md`](adding_a_benchmark.md).
- Not a research benchmark. Use `results/<sweep>/report.{md,html}` for
  detailed reviewer-facing artifacts on a single batch.
- Not a substitute for plugin READMEs documenting limitations.
