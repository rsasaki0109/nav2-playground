# Planner Plugin Template

A minimal but **buildable** `nav2_core::GlobalPlanner` plugin. The template
loads through pluginlib and returns a two-point start→goal path so the
controller has something to follow.

## Layout

```text
tools/templates/planner_plugin/
  CMakeLists.txt
  package.xml
  plugin.xml
  manifest.yaml
  README.md
  config/default.yaml
  include/nav2_pg_my_planner/my_planner.hpp
  src/my_planner.cpp
```

Default placeholders (all renamable with a single `find`/`sed`):

| Placeholder | Default |
| --- | --- |
| Registry id | `pg_my_planner` |
| ROS package name | `nav2_pg_my_planner` |
| C++ namespace | `nav2_pg_my_planner` |
| C++ class | `MyPlanner` |

## Recipe

1. Copy the template into the planners tree:

   ```bash
   cp -r tools/templates/planner_plugin \
         src/plugins/planners/nav2_pg_my_planner
   ```

2. Rename the package + class. Pick a new short ROS package name (e.g.
   `nav2_pg_foo`) and class (e.g. `FooPlanner`):

   ```bash
   cd src/plugins/planners/nav2_pg_my_planner
   # Rewrite namespace, class, and source-filename references in file contents.
   grep -RIl 'nav2_pg_my_planner' . | xargs sed -i 's/nav2_pg_my_planner/nav2_pg_foo/g'
   grep -RIl 'MyPlanner'           . | xargs sed -i 's/MyPlanner/FooPlanner/g'
   grep -RIl 'my_planner'          . | xargs sed -i 's/my_planner/foo_planner/g'
   # Move the directory and the renamed source files on disk.
   git mv include/nav2_pg_my_planner include/nav2_pg_foo
   git mv include/nav2_pg_foo/my_planner.hpp include/nav2_pg_foo/foo_planner.hpp
   git mv src/my_planner.cpp                 src/foo_planner.cpp
   cd -
   mv src/plugins/planners/nav2_pg_my_planner src/plugins/planners/nav2_pg_foo
   ```

3. Update `manifest.yaml` `id:` and update `registry/plugins.yaml` with the
   new plugin entry (point at the new manifest path and overlay).

4. Build and verify discovery:

   ```bash
   make build
   make check-plugins
   ```

5. Run the smoke benchmark in metadata mode and (optionally) ROS mode:

   ```bash
   make bench BENCHMARK=planner_basic PLUGIN=pg_foo
   make bench-ros BENCHMARK=planner_basic PLUGIN=pg_foo
   ```

## What to edit

Replace the body of `MyPlanner::createPlan` in
`src/my_planner.cpp`. The default implementation returns a two-point path
(`[start, goal]`), which is enough for empty-room smoke runs but fails in
maze scenarios — as designed for a template.

Document your algorithm in `README.md` and list honest limitations in
`manifest.yaml.limitations` before submitting a PR.
