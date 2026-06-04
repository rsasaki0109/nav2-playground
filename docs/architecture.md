# Architecture

nav2-playground is an experimentation layer for Nav2 plugins.

The primary boundary is the existing Nav2 plugin boundary:

- Planners implement `nav2_core::GlobalPlanner`.
- Controllers implement `nav2_core::Controller`.
- Behaviors use Nav2 behavior plugins.
- Behavior Tree logic uses Nav2 BT plugins.
- Costmap changes use Nav2 costmap layers.

The repo should not introduce a parallel navigation framework. A contribution is
valuable when it can be launched, benchmarked, reproduced, visualized, and
compared through Nav2.

## Root Metadata

- `registry/plugins.yaml` indexes baseline and in-tree plugins.
- `registry/scenarios.yaml` indexes launchable scenarios.
- `registry/benchmarks.yaml` indexes benchmark matrices.
- `scenarios/**/scenario.yaml` describes map, task, simulator backend, runtime,
  and required metrics.
- `benchmarks/*.yaml` selects plugins, scenarios, seeds, outputs, and CI gates.

## ROS Packages

ROS packages live under `src/`:

- `nav2_playground_bringup`: launch files, maps, params, RViz config.
- `nav2_playground_eval`: benchmark runner and reports.
- `nav2_playground_viz`: offline visualization helpers.
- `plugins/**`: in-tree plugin examples and prototypes.

## Abstraction Rule

Do not add a generic abstraction before two concrete examples need it. Start
with explicit manifests, scenarios, benchmarks, commands, and artifacts.

