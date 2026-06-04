# AGENTS.md

## Project Goal

This repository turns navigation papers into runnable Nav2 experiments.

## Core Philosophy

A paper is not implemented until it can be launched, benchmarked, reproduced,
visualized, and compared through Nav2.

The repo should stay Nav2-first. Prefer Nav2 plugin interfaces, Nav2 params
overlays, launch files, benchmark artifacts, and explicit YAML metadata over
custom framework abstractions.

## Never Do

- Do not create a new navigation framework.
- Do not add a new abstraction before two concrete examples need it.
- Do not change benchmark metrics without updating `docs/metric_definitions.md`.
- Do not commit large model weights.
- Do not hide dependencies in local shell history.
- Do not bypass Nav2 plugin boundaries for planners, controllers, behaviors,
  costmap layers, or BT nodes unless a documented limitation requires it.

## Always Do

- Add or update `manifest.yaml` for each plugin.
- Add a README with exact run commands.
- Add or select a scenario and benchmark.
- Run `make build`.
- Run `make smoke`.
- Write `results/latest/run.md` summary when generating results.
- Prefer Nav2 plugin interfaces over custom APIs.

## Common Commands

```bash
make setup
make build
make test
make smoke
make smoke-ros
make bench BENCHMARK=planner_basic PLUGIN=builtin_navfn_rpp
make bench-ros BENCHMARK=planner_basic PLUGIN=builtin_navfn_rpp
make report
make validate
```

## Adding A Planner

Start from `tools/templates/planner_plugin`.
Read `docs/adding_a_planner.md`.
Do not edit `nav2_playground_eval` unless the manifest schema is insufficient.

## Adding A Controller

Start from `tools/templates/controller_plugin`.
Read `docs/adding_a_controller.md`.
Do not edit `nav2_playground_eval` unless the manifest schema is insufficient.

## AI Coding Rules

1. Every package has `README.md`.
2. Every plugin has `manifest.yaml`.
3. Every benchmark has an exact command.
4. Every generated result has `schema_version`.
5. Every failure mode gets a `docs/known_failure_modes.md` entry.
6. No launch file over about 200 LOC.
7. No hidden global state in scripts.
8. Prefer explicit YAML over clever Python.
9. Prefer one obvious way to run.
10. PR summaries include commands run and result artifact paths.

## Local Shell Rule

This workspace also imports `$HOME/.codex/RTK.md`; shell commands should be
prefixed with `rtk` when operating through Codex.
