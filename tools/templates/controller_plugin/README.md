# Controller Plugin Template

A minimal but **buildable** `nav2_core::Controller` plugin. The template
loads through pluginlib and emits a forward velocity scaled by heading error
toward the path tip — enough to drive a few centimetres on an empty map.

## Layout

```text
tools/templates/controller_plugin/
  CMakeLists.txt
  package.xml
  plugin.xml
  manifest.yaml
  README.md
  config/default.yaml
  include/nav2_pg_my_controller/my_controller.hpp
  src/my_controller.cpp
```

Default placeholders (all renamable with a single `find`/`sed`):

| Placeholder | Default |
| --- | --- |
| Registry id | `pg_my_controller` |
| ROS package name | `nav2_pg_my_controller` |
| C++ namespace | `nav2_pg_my_controller` |
| C++ class | `MyController` |

## Recipe

1. Copy the template into the controllers tree:

   ```bash
   cp -r tools/templates/controller_plugin \
         src/plugins/controllers/nav2_pg_my_controller
   ```

2. Rename the package + class. Pick a new short ROS package name (e.g.
   `nav2_pg_bar`) and class (e.g. `BarController`):

   ```bash
   cd src/plugins/controllers/nav2_pg_my_controller
   # Rewrite namespace, class, and source-filename references in file contents.
   grep -RIl 'nav2_pg_my_controller' . | xargs sed -i 's/nav2_pg_my_controller/nav2_pg_bar/g'
   grep -RIl 'MyController'           . | xargs sed -i 's/MyController/BarController/g'
   grep -RIl 'my_controller'          . | xargs sed -i 's/my_controller/bar_controller/g'
   # Move the directory and the renamed source files on disk.
   git mv include/nav2_pg_my_controller include/nav2_pg_bar
   git mv include/nav2_pg_bar/my_controller.hpp include/nav2_pg_bar/bar_controller.hpp
   git mv src/my_controller.cpp                 src/bar_controller.cpp
   cd -
   mv src/plugins/controllers/nav2_pg_my_controller src/plugins/controllers/nav2_pg_bar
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
   make bench BENCHMARK=controller_basic PLUGIN=pg_bar
   make bench-ros BENCHMARK=controller_basic PLUGIN=pg_bar
   ```

## What to edit

Replace the body of `MyController::computeVelocityCommands` in
`src/my_controller.cpp`. The default implementation is intentionally a one-line
heading-error proportional controller — it will move the robot but ignore the
path geometry beyond the final pose.

Document your control law in `README.md` and list honest limitations in
`manifest.yaml.limitations` before submitting a PR.
