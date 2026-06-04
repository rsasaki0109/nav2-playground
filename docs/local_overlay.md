# Local ROS Overlay (`.local/ros-overlay`)

`make setup` runs `tools/scripts/bootstrap_loopback_sim.sh`, which can stage
`nav2_loopback_sim`, `tf_transformations`, and `python3-transforms3d` into
`.local/ros-overlay/` when those packages are not already available from the
system ROS installation.

This is a **local fallback**, not a release or CI artifact.

## When It Triggers

The script:

1. Sources `/opt/ros/${ROS_DISTRO}/setup.bash`.
2. Returns immediately (no-op) if `nav2_loopback_sim` is already discoverable
   via `ros2 pkg prefix`.
3. Otherwise uses `apt-get download` (no `sudo`) to fetch the relevant
   `.deb` packages into `.local/debs/` and extracts them into
   `.local/ros-overlay/`.
4. Writes a `setup.bash` in that overlay that prepends the staged paths to
   `AMENT_PREFIX_PATH`, `LD_LIBRARY_PATH`, and `PYTHONPATH`.

The Makefile targets (`build`, `smoke-ros`, `bench-ros`, `launch-loopback`,
`check-plugins`) source `.local/ros-overlay/setup.bash` after
`/opt/ros/jazzy/setup.bash`, so the overlay is transparent once it exists.

## What It Is Not

- It is not a substitute for installing the system Nav2 stack. If you can
  install `ros-jazzy-nav2-loopback-sim` system-wide (or via the Docker image
  in `docker/`), do that instead.
- It is not the path used in CI. `build.yml` runs through
  `ros-tooling/action-ros-ci`, which installs ROS packages via apt; the
  overlay does not get exercised there.
- It is not version-pinned across machines. The overlay is whatever
  `apt-get download` resolved at the time `make setup` ran.

## Cleaning It Up

The overlay is entirely self-contained under `.local/`:

```bash
rm -rf .local/ros-overlay .local/debs
```

Re-run `make setup` to recreate it if needed.

## Why It Exists

Some contributor machines (especially rootless Linux setups and
multi-tenant lab boxes) cannot install system packages but can still run
`apt-get download`. The overlay keeps the on-ramp short for those cases
without introducing a sudo dependency into the documented setup flow.
