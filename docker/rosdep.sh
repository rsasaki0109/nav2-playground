#!/usr/bin/env bash
set -euo pipefail

if ! command -v rosdep >/dev/null 2>&1; then
  echo "rosdep is not installed"
  exit 1
fi

if [ "$(id -u)" -ne 0 ] && command -v sudo >/dev/null 2>&1 && ! sudo -n true >/dev/null 2>&1; then
  echo "No passwordless sudo; skipping rosdep apt install."
  echo "Run inside the devcontainer/Docker image, or install ROS dependencies manually."
  exit 0
fi

if [ ! -f /etc/ros/rosdep/sources.list.d/20-default.list ]; then
  sudo rosdep init || true
fi

rosdep update
rosdep install --from-paths src --ignore-src -r -y --rosdistro "${ROS_DISTRO:-jazzy}"
