#!/usr/bin/env bash
set -e

source "/opt/ros/${ROS_DISTRO:-jazzy}/setup.bash"
if [ -f /ws/.local/ros-overlay/setup.bash ]; then
  source /ws/.local/ros-overlay/setup.bash
fi
if [ -f /ws/install/setup.bash ]; then
  source /ws/install/setup.bash
fi

exec "$@"
