# PLAN.md

Last updated: 2026-05-22 (afternoon: M2.5 runner hardening + plugin discovery
check + report aggregates + baseline artifacts + CI lint/build/smoke updates +
educational plugin README expansion + buildable planner/controller templates +
scenario-driven launch-loopback + M5 template walkthrough with two recipe
fixes + scenario runtime-field validation in `make validate` + execution-mode
/ smoke-ros / local-overlay docs + expanded `adding_a_benchmark.md`
+ `summary.csv` carries `execution_mode`/`started_at` + expanded
`metric_definitions.md` / `reproducibility.md` + `make help` default target
+ first clean local `make smoke-ros` run with exit-zero, `Goal succeeded`,
and no residual processes; M2.5 promoted to Done
+ ros_runner final-pose frame fix (use feedback.current_pose in map frame
so final_position_error_m drops from 1.486 m to 0.241 m for
`builtin_navfn_rpp` on `static/empty_room_goal`); smoke-ros confirmed
multi-plugin (navfn_rpp + pg_straightline_planner OK, smac2d_rpp shows
overlay-tuning gap recorded under M3); CI `smoke_loopback.yml` now has
a `smoke-ros` job alongside the metadata smoke
+ ros_runner `/cmd_vel` subscription with mean/max/smoothness measured
from samples (navfn_rpp success run: mean=0.276, max=0.300,
smoothness=0.0016); six-plugin smoke-ros sweep with all failures
recorded under "Baseline Overlay Tuning Gaps (M3)" in
`docs/known_failure_modes.md`
+ M3 baseline closeout: `builtin_smac2d_mppi` overlay populated with the
full nav2_bringup MPPI critics block (success, dist≈4.6 m, err≈0.37 m,
mean cmd 0.39 m/s vs. previous 0.065 m/s); `builtin_smac2d_rpp` now
passes after the upstream ros_runner frame fix (success, err≈0.32 m);
`maze_small_goal × builtin_navfn_rpp` ROS run confirms the runner is
scenario-agnostic (success, err≈0.25 m, 33 s); `pg_pure_pursuit_controller`
left as documented `educational_prototype` timeout — see
`docs/known_failure_modes.md#educational-purepursuit-convergence-limit`.
Baseline matrix is now 5/6 success; the remaining timeout is by design.
+ Leaderboard MVP shipped: `nav2pg leaderboard` (+ `make leaderboard`)
ingests every batch `metrics.json` under `results/baselines/` and emits
`leaderboard.md` / `leaderboard.html` with per-plugin aggregates and
plugin × scenario matrices for success rate, mean time-to-goal, and
mean final position error. Plugin order is `(success_rate desc,
mean_time_to_goal asc)` — a soft tiebreaker, *not* a single scalar
score, so the project's "metric vector, not one number" rule still
holds. Baseline regenerator extended to all six registry plugins;
current local snapshot covers 72 runs across 6 plugins × 4 scenarios.
Workflow documented in `docs/leaderboard.md`; README links it.
+ Leaderboard wiring follow-up: `tools/scripts/promote_baseline.sh`
copies a `results/<dir>/` batch into
`results/baselines/<plugin>/<benchmark>/` (with `smoke_ros` as the
convention for ROS-mode smoke). Promoted ROS-mode smoke for all six
registry plugins on `static/empty_room_goal`; leaderboard now shows
78 runs across 19 batches, with `pg_pure_pursuit_controller` at
0.88 success (one intentional ROS timeout) and `pg_straightline_planner`
at 0.62 (maze failure in metadata + clean empty-room ROS run).
`smoke_loopback.yml` `smoke` job now also runs `make baselines` /
`make leaderboard` and uploads the leaderboard as a separate
`leaderboard` artifact.
+ PR diff ships: `nav2pg diff --baseline-dir results/baselines
--candidate-dir <results>` (`make diff`) renders per-(plugin, scenario)
deltas and regression markers between any two batches, plus
only-in-baseline / only-in-candidate lists. 4 new tests
(`test_diff.py`) cover the delta computation, regression flags, and
output files. Doc lives in `docs/leaderboard.md#diffing-a-pr-against-baselines`.
+ Diff wired into CI: `smoke_loopback.yml` `smoke` job now also runs
`make diff DIFF_CANDIDATE=results/latest` and uploads a `diff`
artifact; the `smoke-ros` job runs the same diff into
`results/diff_ros/` and uploads `smoke-ros-diff`. PR reviewers can
download the diff artifact to see candidate-vs-baseline deltas
without re-running anything locally. PR gates remain `success`,
`timeout`, schema validity, and `require_success_for` — the diff is
informational, exactly as documented in
`adding_a_benchmark.md`.
+ Visualisation artifacts: `ros_runner._navigate_with_simple_commander`
now writes `trajectory.csv` (odom xy samples) and `cmd_vel.csv`
(t, linear_x, angular_z samples) per ROS run.
`nav2_playground_viz` has matplotlib-backed `render_trajectory` and
`render_velocity`, plus a `nav2pg viz <target>` (`make viz`) CLI
that walks a directory tree for `trajectory.csv` and emits
`trajectory.png` / `cmd_vel.png` next to each pair. Matplotlib is
soft-required: missing matplotlib downgrades to a warning and the
command exits zero. 3 new tests under `nav2_playground_viz/test/`
exercise the renderers (skipped when matplotlib is absent).
+ Pages publishing: new `leaderboard_pages.yml` workflow runs on push
to `main`, regenerates baselines + leaderboard, stages the HTML and
the `results/baselines/` tree as a site, and deploys via
`actions/deploy-pages@v4`. Requires the repo Pages source to be
"GitHub Actions"; the setup step is documented in
`docs/leaderboard.md#publishing-the-leaderboard`.
+ Multi-seed ROS baselines: ran 5 plugins × 3 seeds on
`static/empty_room_goal` and promoted each to
`results/baselines/<plugin>/smoke_ros_multiseed/`. Leaderboard now
covers 93 runs across 24 batches, with stable per-plugin means
(navfn_rpp 13.1s/3.88m/err 0.08, smac2d_rpp 12.0s/3.52m/err 0.11,
smac2d_mppi 12.5s/4.52m/err 0.18, theta_star_dwb 13.1s/3.76m/err 0.12).
+ Launch race mitigation: ros_runner retries the loopback launch up to
two extra times when `_wait_for_nav2_active` raises (either
"Failed to bring up all requested nodes" or plain timeout) before
returning a failure. The retry boundary respects the per-run
`deadline`; retry attempts append `[runner] launch attempt N failed`
to `launch.log` for traceability. The TF-race symptom is recorded
in `docs/known_failure_modes.md#local-costmap-activation-race-auto-retried`.
+ Reviewer surface polish: `write_html_report` now scans for per-run
`trajectory.png` / `cmd_vel.png` (single-run or batch `runs/<id>/`)
and embeds them under a "Visualisations" section, so `make report`
after `make viz` produces a self-contained report.html. 2 new
report tests cover the embed and the no-PNG fallback.
`smoke_loopback.yml` now posts the metadata diff and the ROS diff
as two sticky PR comments via `actions/github-script@v7`, updating
existing comments in place by HTML marker. Workflow gained
`pull-requests: write` permission scoped to the file.
+ Scenario coverage expansion: ran a 3 plugins × 3 extra scenarios
ROS sweep (`maze_small_goal`, `narrow_corridor_goal`,
`multi_goal_patrol`) and promoted each batch to
`results/baselines/<plugin>/smoke_ros_<scenario_slug>/`. Leaderboard
now reflects 102 runs across 24+ batches with a real per-scenario
success-rate matrix. Notable findings: `narrow_corridor_goal` is
hard for all defaults (0.75–0.86 success), `theta_star_dwb` fails
fast on `maze_small_goal` (planner abort), and the navfn_rpp /
smac2d_rpp baselines stay at 0.95+ aggregate. These are honest
defaults, not regressions — recorded as M3 follow-on rather than
chased here.
+ True main-vs-PR diff: smoke job now checks out `origin/main` via
`git worktree`, regenerates `results/baselines/` inside the
worktree with `make baselines`, and points `DIFF_BASELINE` at the
worktree's baselines so the PR diff actually shows what the PR
changed relative to main (not its own self). The fallback (push to
main, or non-main base ref) keeps the in-tree compare. The PR
comment header now includes a "main vs PR" label so reviewers
know which baseline produced the deltas. ROS diff stays on the
in-tree compare because regenerating ROS baselines in CI would
burn ~15 min per PR. Documented in
`docs/leaderboard.md#pr-diff-baseline-source`.)

This plan is the working roadmap for nav2-playground. It is intentionally more
operational than visionary: every milestone should translate into commands,
artifacts, and reviewable repository changes.

## North Star

nav2-playground should be an experimentation layer for Nav2 plugins, not an
alternative navigation framework.

The unit of value is:

```text
paper / idea
  + Nav2-compatible plugin
  + minimal runnable config
  + scenario
  + benchmark result
  + reproducible command
  + README explaining assumptions
```

A paper is not implemented here until it can be launched, benchmarked,
reproduced, visualized, and compared through Nav2.

## Design Rules

1. Nav2 first, custom framework last.
2. Use Nav2 plugin boundaries directly:
   `nav2_core::GlobalPlanner`, `nav2_core::Controller`, Nav2 behavior plugins,
   Nav2 BT plugins, pluginlib, and Nav2 params overlays.
3. Do not invent planner/controller/simulator APIs in the MVP.
4. Add abstractions only after two or three concrete examples need the same
   code path.
5. Benchmark artifacts are first-class source material.
6. CI should be headless-first and deterministic-first.
7. Research contributions may be imperfect, but they must be comparable.
8. Every PR should make the next PR easier.
9. The repo should be readable by humans and coding agents.

## Non-Goals For MVP

The MVP should not include:

- a production-grade navigation stack
- a new navigation server
- a generic simulator SDK
- VLM navigation
- diffusion policy training
- Isaac Sim integration
- large ML checkpoints
- leaderboard infrastructure
- strict performance regression gates

Those can become later phases only after the Nav2 plugin, scenario, benchmark,
and artifact contracts are stable.

## Current Repository State

Status terms:

- Done: implemented and locally verified.
- Partial: implemented but needs another verification or cleanup pass.
- Planned: not implemented yet.

Current status:

| Area | Status | Notes |
| --- | --- | --- |
| Repo skeleton | Done | README, AGENTS, contributing docs, governance, license, Makefile, CI skeletons exist. |
| Metadata layout | Done | `registry/`, `scenarios/`, `benchmarks/`, and plugin manifests exist. |
| Metadata validation | Done | `make validate` passes; scenario YAML must now declare `sim.{backend,launch_package,launch_file}`, `map.{package,path}`, `task.type`, `task.start.{x,y,yaw}`, and at least one fully populated `task.goals` entry. |
| Metadata smoke | Done | `make smoke` writes `results/latest` artifacts in metadata mode. |
| ROS build | Done | `make build` builds all five ROS packages locally. |
| ROS tests | Done | `make test` passes local colcon tests. |
| Rootless loopback bootstrap | Partial | `make setup` skips non-passwordless sudo and creates `.local/ros-overlay`; this is useful locally but should remain a fallback, not the primary CI path. |
| Loopback launch | Partial | Nav2 lifecycle reaches active with `nav2_loopback_sim`; launch is still being hardened. |
| ROS smoke runner | Done | `--execution-mode ros` runs end-to-end: 2026-05-22 local `make smoke-ros ROS_DOMAIN_ID=79` exited zero, `bt_navigator` returned `Goal succeeded`, metrics/reports written, no residual repo-owned processes. Known caveats (loopback final-pose drift and shutdown-time `nav2_container` SIGSEGV) are documented in `docs/known_failure_modes.md`. |
| Built-in baselines | Partial | Registry and params overlays exist for initial Nav2 baseline stacks. |
| Educational planner plugin | Done | `nav2_pg_straightline_planner` builds and exports through pluginlib. |
| Educational controller plugin | Done | `nav2_pg_pure_pursuit_controller` builds and exports through pluginlib. |
| Reports | Partial | HTML/Markdown/CSV artifacts exist; `run.md`/`report.html` now show per-plugin aggregates (success rate, mean time/distance/final error/smoothness) plus execution mode and per-run `error_code`. Visualization plots are still placeholder-level. |
| CI workflows | Partial | `lint.yml` now runs `ruff`, `yamllint`, `pytest`, metadata `validate`, and the plugin discovery script. `build.yml` runs `make check-plugins` after `colcon build`. `smoke_loopback.yml` validates required artifact files exist. All jobs still need a full GitHub Actions run. |

## Commands Verified Locally

These commands have passed locally:

```bash
make setup
make validate
make build
make test
ruff check src/nav2_playground_eval src/nav2_playground_viz tools/scripts
make smoke
```

Important caveat:

```bash
make smoke-ros
```

now also passes end-to-end locally (2026-05-22): exits zero, writes
`results/latest/metrics.json` with `execution_mode: "ros"`,
`outcome.success: true`, and a `runs/<plugin>__<scenario>__seed0/launch.log`
that ends with `Goal succeeded` followed by lifecycle shutdown. Final-pose
metric drift and the post-success `nav2_container` SIGSEGV are documented
non-fatal caveats in `docs/known_failure_modes.md`. Treat the command as
the canonical M2.5 gate going forward; promote to CI once it has been
reproduced on a CI-equivalent image.

## Milestone Plan

### M0: README-Driven Skeleton

Goal:

Make the repository understandable before the navigation system is impressive.

Done when:

- `README.md` explains what the repo is and is not.
- `AGENTS.md` exists and is the source of truth for coding-agent behavior.
- `CLAUDE.md` and `.cursor/rules/nav2-playground.mdc` point to `AGENTS.md`.
- `Makefile` exposes the common commands.
- `docker/Dockerfile.jazzy` and `.devcontainer/devcontainer.json` exist.
- `registry/`, `scenarios/`, `benchmarks/`, and `docs/` exist.

Current state:

Mostly done.

Remaining cleanup:

- Keep README command examples synchronized with Makefile targets.
- Keep AGENTS/CLAUDE/Cursor rules short and non-conflicting.
- Add a short "known local fallback" note for `.local/ros-overlay` behavior.

Verification:

```bash
make validate
make smoke
```

### M1: Loopback Nav2 Bringup

Goal:

Launch Nav2 with `nav2_loopback_sim` and an empty-room map in a headless
environment.

Done when:

- `make build` passes.
- `make launch-loopback` starts map server, loopback simulator, robot state
  publisher, and Nav2 lifecycle nodes.
- Nav2 navigation lifecycle reaches active.
- The launch accepts map and initial pose arguments.
- The launch does not require Gazebo, RViz, real hardware, or manual shell state.
- The command can run under a separate `ROS_DOMAIN_ID`.

Current state:

Partial. The launch can reach active lifecycle state, and the local bootstrap can
provide `nav2_loopback_sim` when sudo apt install is unavailable. Remaining work
is mostly cleanup and repeatability.

Immediate tasks:

- Verify `make launch-loopback ROS_DOMAIN_ID=79` after a clean build.
- Reduce noisy warnings where possible without hiding real failures.
- Done: `make launch-loopback SCENARIO=<id>` now resolves map and initial
  pose from `scenarios/<id>/scenario.yaml` via
  `tools/scripts/launch_loopback_for_scenario.py`, mirroring the ROS smoke
  runner.
- Keep initial pose publication configurable through launch arguments.
- Document the non-fatal first transform lookup warning from loopback.

Verification:

```bash
make setup
make build
timeout 30s make launch-loopback ROS_DOMAIN_ID=79
timeout 30s make launch-loopback SCENARIO=static/maze_small_goal ROS_DOMAIN_ID=79
```

Expected result:

- `map_server` reads the selected map.
- `loopback_simulator` initializes.
- `lifecycle_manager_navigation` reports managed nodes active.
- Timeout kills the long-running launch; this is acceptable for a launch check.

### M2: Benchmark Runner

Goal:

Make benchmark artifacts reproducible before adding many algorithms.

Done when:

- `nav2pg list plugins` works.
- `nav2pg list scenarios` works.
- `nav2pg list benchmarks` works.
- `nav2pg validate` validates registries, manifests, scenarios, and benchmarks.
- `make smoke` writes:

```text
results/latest/
  metrics.json
  summary.csv
  report.html
  report.md
  run.md
```

Current state:

Metadata mode is done. ROS execution mode is partial.

Immediate tasks:

- Keep metadata mode independent from ROS imports.
- Harden ROS mode process cleanup.
- Add failure artifacts when ROS mode fails before metrics generation.
- Make `results/latest/run.md` say whether execution mode was metadata or ROS.
- Ensure `results/latest` never contains stale root artifacts from a previous run.
- Done: `make validate` now enforces scenario runtime fields
  (`sim.{backend,launch_package,launch_file}`, `map.{package,path}`,
  `task.type`, `task.start.{x,y,yaw}`, populated `task.goals`) so missing
  scenario data fails at metadata time instead of at `make launch-loopback`
  / `make smoke-ros` time. `launch_loopback_for_scenario.py` raises
  SystemExit with the scenario id and field name on the same gaps.

Verification:

```bash
make smoke
make report
```

### M2.5: ROS Smoke Runner

Goal:

Turn loopback launch into one real NavigateToPose smoke benchmark.

Status: Done locally (2026-05-22). Promote to CI is the remaining follow-on.

Done when (all met):

- `make smoke-ros` builds packages, launches loopback Nav2, sends the
  `static/empty_room_goal` goal, receives a terminal action result, writes
  metrics, writes reports, and stops all child processes. ✓
- A failed action still writes a useful failure artifact. ✓ (see
  `docs/known_failure_modes.md` error_code taxonomy)
- No repo-owned `ros2 launch`, `loopback_simulator`, or `nav2_container`
  processes remain after command exit. ✓

Known caveats (non-blocking, documented):

- Shutdown SIGSEGV from `component_container_isolated` happens *after* the
  metric capture and does not affect `make smoke-ros` exit code. See
  `docs/known_failure_modes.md`.
- The original "loopback final-pose drift" caveat was actually a frame
  mismatch (`/odom` vs `map`) and has been fixed in `ros_runner.py`:
  `final_position_error_m` now derives from
  `BasicNavigator.getFeedback().current_pose` (map frame). Verified on
  2026-05-22: 1.486 m → 0.241 m for `builtin_navfn_rpp` on
  `static/empty_room_goal`. See `docs/known_failure_modes.md` for the
  full write-up.

Done follow-on (2026-05-22):

- `smoke_loopback.yml` gained a `smoke-ros` job that installs Jazzy +
  `nav2_loopback_sim` + `nav2_simple_commander`, builds via
  `ros-tooling/action-ros-ci`, runs `make smoke-ros`, asserts
  `execution_mode == "ros"` / `success == true`, and fails if residual
  repo-owned processes remain.
- ros_runner metric-capture timing fix verified end-to-end via two
  plugins (`builtin_navfn_rpp` ✓, `pg_straightline_planner` ✓);
  `builtin_smac2d_rpp` runs cleanly but the controller hits a recovery
  loop with the current overlay — recorded under M3.

Done follow-on (cont., 2026-05-22):

- `ros_runner.py` now subscribes to `/cmd_vel` and computes
  `mean_cmd_speed_mps` / `max_cmd_speed_mps` from
  `abs(cmd_vel.linear.x)` samples, plus `cmd_vel_smoothness` as the mean
  absolute difference between consecutive samples. Verified on
  `builtin_navfn_rpp` (`mean=0.276`, `max=0.300`, `smoothness=0.0016`)
  and the other plugins (non-zero smoothness on failure runs as well).
  `metric_definitions.md` updated to reflect the real computation.
- Multi-plugin `make smoke-ros` sweep (six plugins): two succeed
  (`builtin_navfn_rpp`, `pg_straightline_planner`), one launch-fails
  (`builtin_theta_star_dwb` due to missing DWB `FollowPath.critics`),
  two fail at action-time (`builtin_smac2d_rpp`, `builtin_smac2d_mppi`),
  one times out (`pg_pure_pursuit_controller`). All failures land
  honestly in `metrics.json`; the runner never raised. Per-plugin
  symptoms are recorded under "Baseline Overlay Tuning Gaps (M3)" in
  `docs/known_failure_modes.md` for the next baseline tuning pass.

Outstanding follow-on:

- (Closed 2026-05-22 PM) Baseline overlay tuning landed for all four
  `builtin_*` baselines on `static/empty_room_goal`. Five of six
  registry plugins now succeed in ROS mode; the remaining
  `pg_pure_pursuit_controller` timeout is intentional and documented
  in `docs/known_failure_modes.md` as an educational-plugin convergence
  limit that needs source enhancements (rotate-to-heading + goal-stop
  window + regulated velocity), not overlay tuning.

Immediate tasks:

1. Add a robust top-level timeout around each ROS run.
2. Treat launch subprocess ownership as part of the artifact contract.
3. Stop launch process groups on success, failure, timeout, and exception.
4. Write `metrics.json` even for launch/action failures.
5. Add a small post-run process check for repo-owned launch processes.
6. Re-run `make smoke-ros` from a clean terminal.

Verification:

```bash
make smoke-ros ROS_DOMAIN_ID=79
pgrep -af 'nav2_playground_bringup loopback_nav2|loopback_simulator|nav2_container'
```

Expected result:

- `make smoke-ros` exits zero.
- The pgrep command should show no repo-owned running loopback processes.
- `results/latest/metrics.json` has `"execution_mode": "ros"`.

### M3: Built-In Baselines

Goal:

Have useful comparison targets on day one.

Baseline stacks:

- `builtin_navfn_rpp`
- `builtin_smac2d_rpp`
- `builtin_theta_star_dwb`
- `builtin_smac2d_mppi`

Done when:

- Each baseline has a registry entry.
- Each baseline has a params overlay.
- Each baseline can be selected through `PLUGIN=<id>`.
- `planner_basic` can compare planner-oriented baselines.
- `controller_basic` can compare controller-oriented baselines.
- Baseline artifacts exist under `results/baselines/`.

Current state:

Registry and overlays exist. Metadata benchmarks work. ROS benchmarks
verified on 2026-05-22 PM after the M3 tuning pass:
`builtin_navfn_rpp`, `builtin_smac2d_rpp`, `builtin_theta_star_dwb`,
and `builtin_smac2d_mppi` all clear `static/empty_room_goal` via
`make smoke-ros` with `final_position_error_m` in the 0.24 – 0.39 m
range. The MPPI baseline required the full nav2_bringup MPPI critics
block in `builtin_smac2d_mppi.yaml`; theta_star_dwb required the
explicit DWB `FollowPath.critics` list plus per-critic scales.
`pg_pure_pursuit_controller` is a documented timeout (educational
plugin limit).

Verification:

```bash
make bench BENCHMARK=planner_basic PLUGIN=builtin_navfn_rpp
make bench BENCHMARK=controller_basic PLUGIN=builtin_smac2d_mppi
```

Later verification:

```bash
make bench-ros BENCHMARK=planner_basic PLUGIN=builtin_navfn_rpp
```

### M4: Educational Plugin Templates

Goal:

Make it easy for contributors and coding agents to copy a minimal working
plugin.

Required in-tree examples:

- `nav2_pg_straightline_planner`
- `nav2_pg_pure_pursuit_controller`

Done when each plugin has:

- `manifest.yaml`
- `README.md`
- `config/default.yaml`
- `package.xml`
- `CMakeLists.txt`
- `plugin.xml`
- `include/`
- `src/`
- a build/test path
- a benchmark command

Current state:

Both plugins build and export. They are intentionally educational, not
production-quality.

Immediate tasks:

- Add clearer "expected behavior" sections to plugin READMEs. (Done:
  `nav2_pg_straightline_planner/README.md` and
  `nav2_pg_pure_pursuit_controller/README.md` list expected per-scenario
  outcomes, parameters, and limitations.)
- Add minimal smoke/compile tests where useful.
- Confirm pluginlib discovery in a scripted check. (Done: `make check-plugins`
  via `tools/scripts/check_plugin_discovery.py`.)
- Keep templates synchronized with actual examples. (Done: 2026-05-22 ―
  `tools/templates/{planner,controller}_plugin/` now ship a buildable
  package skeleton (`CMakeLists.txt`, `package.xml`, `include/`, `src/`)
  using `nav2_pg_my_planner` / `nav2_pg_my_controller` placeholders that
  build before any sed-rename. READMEs and `docs/adding_a_{planner,controller}.md`
  describe the copy/rename recipe.)

Verification:

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
ros2 plugin list | grep nav2_pg
```

### M5: First External-Style Research PR

Goal:

Prove a new contributor can add a paper-inspired plugin without editing the
runner.

Done when a contributor can add:

```text
src/plugins/planners/my_paper_planner/
  manifest.yaml
  README.md
  config/default.yaml
  package.xml
  CMakeLists.txt
  plugin.xml
  include/
  src/
```

and run:

```bash
make bench BENCHMARK=planner_basic PLUGIN=my_paper_planner
```

Later, after M2.5:

```bash
make bench-ros BENCHMARK=planner_basic PLUGIN=my_paper_planner
```

Acceptance criteria:

- It builds.
- It is discoverable through pluginlib.
- It has honest limitations.
- It has at least one selected benchmark.
- It writes metrics artifacts.
- It does not require hidden shell state or local-only dependencies.

Walkthrough status (2026-05-22):

- Both `tools/templates/planner_plugin` and
  `tools/templates/controller_plugin` were copied, renamed via the
  template README recipe, built with `colcon`, registered in
  `registry/plugins.yaml`, and run through `make bench` in metadata
  mode. All acceptance criteria above were observed.
- Two gaps were caught and fixed in the template README: the rename
  recipe now also seds the `my_planner` / `my_controller` filename
  root, so `CMakeLists.txt` (which references `src/<file>.cpp`) and the
  `.cpp` include line stay consistent after `git mv`. The same caveat
  is documented in `docs/adding_a_planner.md` and
  `docs/adding_a_controller.md` under "Troubleshooting the rename".

## Immediate Backlog

Priority order:

1. Harden `make smoke-ros`. (Done: top-level deadline, group-signal escalation,
   failure-safe metrics, residual-process warning. Local end-to-end run
   verified 2026-05-22: exit 0, `Goal succeeded`, no residual processes.
   Documented caveats: loopback final-pose drift, post-success
   `nav2_container` SIGSEGV.)
2. Add failure-safe ROS metrics writing. (Done: `ros_runner.run_ros_navigation`
   always writes `metrics.json` with classified `error_code` and `message`.)
3. Add post-run process cleanup checks. (Done: residual `nav2_playground_bringup`,
   `loopback_simulator`, `nav2_container` PIDs are reported via stdout and
   appended to `launch.log`.)
4. Make scenario map selection flow cleanly into generated Nav2 params.
   (Done: `_write_nav2_params` writes `map_server.yaml_filename` from the
   scenario `map.path` before launching.)
5. Add a simple command for plugin discovery validation. (Done:
   `make check-plugins` runs `tools/scripts/check_plugin_discovery.py`,
   which prefers `ros2 pluginlib classes` and falls back to install share/.)
6. Add CI jobs that run metadata validation and build in Docker. (Done:
   lint job runs ruff/yamllint/pytest/validate/check-plugins; build job runs
   `ros-tooling/action-ros-ci` against Jazzy and then `make check-plugins`.)
7. Add a lightweight smoke-loopback CI job once ROS smoke is stable locally.
   (Done: `smoke_loopback.yml` has both a metadata `smoke` job and a
   `smoke-ros` job. The ROS job installs `ros-jazzy-nav2-loopback-sim`
   plus `ros-jazzy-nav2-simple-commander`, builds via
   `ros-tooling/action-ros-ci`, runs `make smoke-ros`, asserts
   `execution_mode == "ros"` and `success == true`, and fails if
   residual repo-owned processes remain. Local verification covered
   `builtin_navfn_rpp` and `pg_straightline_planner`.)
8. Improve report content enough to compare at least success/time/distance/final
   error across runs. (Done: `run.md` and `report.html` show per-plugin
   aggregates: success rate, mean time/distance/final error/smoothness, plus
   per-run execution mode and `error_code`.)
9. Add first baseline artifacts for built-in stacks. (Done: `make baselines`
   regenerates `results/baselines/<plugin>/<benchmark>/` for each builtin
   stack against its recommended benchmark; metadata mode only.)
10. Document current known failure modes from loopback and ROS smoke. (Done:
    `docs/known_failure_modes.md` covers the loopback first-transform warning,
    ROS smoke residual cleanup, error_code taxonomy, and PYTHONPATH override
    pitfall.)

## Runner Architecture Plan

The runner should stay simple.

Metadata mode:

- reads registry/plugin/scenario/benchmark YAML
- synthesizes deterministic placeholder metrics
- writes artifacts
- never imports ROS modules

ROS mode:

- reads the same registry/plugin/scenario/benchmark YAML
- generates a per-run Nav2 params file
- launches the scenario launch file
- waits for Nav2 readiness
- sends goals through Nav2 Simple Commander or action clients
- collects odom/cmd_vel/action feedback
- writes the same metrics schema
- stops all subprocesses

Do not add:

- `SimulationBackend`
- `MetricProvider`
- `PolicyAdapter`
- `ExperimentGraph`

until there are at least two concrete simulator or metric implementations that
would actually share the interface.

## Artifact Contract

Every completed run should produce:

```text
metrics.json
summary.csv
report.html
report.md
run.md
```

ROS runs should additionally produce:

```text
runs/<plugin>__<scenario>__seed<seed>/
  metrics.json
  nav2_params.generated.yaml
  launch.log
```

Optional later artifacts:

```text
trajectory.csv
cmd_vel.csv
trajectory.png
velocity.png
costmap_overlay.png
run.bag
```

The core metrics schema should remain stable:

- `success`
- `timeout`
- `error_code`
- `time_to_goal_s`
- `distance_traveled_m`
- `final_position_error_m`
- `final_yaw_error_rad`
- `mean_cmd_speed_mps`
- `max_cmd_speed_mps`
- `cmd_vel_smoothness`
- `recovery_count`

Do not introduce a single scalar leaderboard score in the MVP.

## Scenario Plan

MVP scenarios:

- `static/empty_room_goal`
- `static/maze_small_goal`
- `static/narrow_corridor_goal`
- `static/multi_goal_patrol`

Nightly/later scenario:

- `dynamic/blocked_corridor_gazebo`

Rules:

- Scenario YAML describes launchable experiments, not a simulator abstraction.
- `sim.backend` may be `loopback` or `gazebo`.
- MVP runner may branch on backend with simple conditionals.
- Scenario start/goals must fit inside the selected map.
- Scenario runtime timeout should be explicit.

## Benchmark Plan

MVP benchmarks:

- `smoke`: one plugin, one empty-room scenario, one seed
- `static_basic`: static loopback comparison
- `planner_basic`: planner-oriented static scenarios and seeds
- `controller_basic`: controller-oriented static scenarios and seeds
- `nightly_gazebo`: optional heavy scenario, not PR-required

PR gates should be strict about:

- build
- plugin discovery
- launch
- no crash
- schema validity
- baseline success

PR gates should be soft about:

- time-to-goal deltas
- path length deltas
- smoothness deltas
- recovery count deltas

Research repos should preserve interesting failures instead of hiding them.

## CI Plan

PR CI:

- `lint.yml`
  - ruff
  - yamllint
  - manifest/schema validation
  - ament lint where available
- `build.yml`
  - rosdep install in Docker/devcontainer
  - colcon build
  - colcon test
- `smoke_loopback.yml`
  - run smoke benchmark
  - validate metrics schema
  - verify baseline success

Nightly CI:

- run planner/controller benchmark matrices
- run multiple seeds
- optionally run Gazebo scenario
- upload `summary.csv`, `metrics.json`, and `report.html`

Near-term CI task:

Make the CI use Docker or a devcontainer path with apt-installed dependencies.
Do not rely on the rootless `.local/ros-overlay` fallback in CI unless apt is
unavailable.

## Documentation Plan

Keep documentation practical and command-driven.

Required docs:

- `docs/architecture.md`
- `docs/adding_a_planner.md`
- `docs/adding_a_controller.md`
- `docs/adding_a_benchmark.md`
- `docs/metric_definitions.md`
- `docs/reproducibility.md`
- `docs/ai_agent_workflow.md`
- `docs/known_failure_modes.md`

Immediate doc updates:

- Add the current loopback failure modes. (Done: `docs/known_failure_modes.md`
  covers the loopback first-transform warning, residual cleanup, error_code
  taxonomy, and PYTHONPATH override pitfall.)
- Document `make smoke-ros`. (Done: `docs/smoke_ros.md` covers prerequisites,
  command, artifact layout, and the failure debug flow; linked from README.)
- Document when to use metadata mode vs ROS mode. (Done:
  `docs/execution_modes.md` compares the two modes field-by-field and
  recommends the validate → smoke → smoke-ros → bench order.)
- Add a short note that `.local/ros-overlay` is a local fallback, not a
  release artifact. (Done: `docs/local_overlay.md` describes when the
  bootstrap stages it, what it is not, and how to clean it; linked from
  README.)

## Known Risks

### Risk: ROS subprocesses remain after failed runs

Impact:

This contaminates later tests and can make results nondeterministic.

Mitigation:

- Always launch with a process group.
- Stop process group in `finally`.
- Add post-run process checks.
- Write failure artifacts before raising.

### Risk: Local shell environment hides missing dependencies

Impact:

A command works on one machine but fails in CI or for contributors.

Mitigation:

- Keep dependencies in Dockerfile, rosdep, devcontainer, and Makefile.
- Avoid relying on shell history.
- Keep rootless bootstrap explicit and documented.

### Risk: Benchmark YAML grows into a framework

Impact:

The repo becomes harder to contribute to than plain Nav2 plugins.

Mitigation:

- Keep scenario YAML launch-oriented.
- Keep backend branching minimal.
- Wait for repeated examples before extracting interfaces.

### Risk: Metrics become misleading

Impact:

Researchers may optimize the wrong thing.

Mitigation:

- Report metric vectors, not one score.
- Keep metric definitions documented.
- Mark proxy metrics honestly.
- Separate CI gates from research comparisons.

### Risk: Educational plugins look like recommended production plugins

Impact:

Users may copy them into robots expecting robust behavior.

Mitigation:

- Keep status fields explicit.
- Add limitations in plugin READMEs.
- Use names that signal playground/educational intent.

## Contributor Workflow Target

The target workflow for a planner PR:

1. Copy `tools/templates/planner_plugin`.
2. Add implementation under `src/plugins/planners/<name>`.
3. Fill `manifest.yaml`.
4. Add `README.md` with exact commands.
5. Add or reuse params overlay.
6. Select a benchmark.
7. Run `make build`.
8. Run `make smoke`.
9. Run `make bench BENCHMARK=planner_basic PLUGIN=<id>`.
10. Attach metrics/report artifacts in the PR.

The target workflow for a controller PR:

1. Copy `tools/templates/controller_plugin`.
2. Add implementation under `src/plugins/controllers/<name>`.
3. Fill `manifest.yaml`.
4. Add `README.md` with exact commands.
5. Add or reuse params overlay.
6. Select `controller_basic` or another benchmark.
7. Run `make build`.
8. Run `make smoke`.
9. Run `make bench BENCHMARK=controller_basic PLUGIN=<id>`.
10. Attach metrics/report artifacts in the PR.

## Review Policy

Review for:

- correct Nav2 plugin boundary
- buildability
- launchability
- artifact generation
- manifest clarity
- README clarity
- honest limitations
- reproducible commands

Do not block early research contributions only because:

- performance is not state of the art
- the implementation is only a prototype
- the paper reproduction is approximate
- the result is an interesting failure

Block or request changes when:

- the plugin bypasses Nav2 without a reason
- dependencies are hidden
- generated artifacts are missing
- benchmark data cannot be reproduced
- README claims exceed the implementation
- large weights or unrelated assets are added

## Next Concrete Work Session

Recommended next sequence:

```bash
make setup
make build
make test
make smoke
make smoke-ros ROS_DOMAIN_ID=79
```

If `make smoke-ros` fails:

1. Inspect `results/latest/runs/*/launch.log`.
2. Inspect `results/latest/runs/*/metrics.json` if it exists.
3. Confirm no repo-owned ROS processes remain.
4. Add the failure mode to `docs/known_failure_modes.md`.
5. Fix the smallest runner/launch issue.
6. Repeat only the ROS smoke command.

Do not expand to Gazebo, VLM, learned policies, or new benchmark abstractions
until M2.5 is reliably green.

