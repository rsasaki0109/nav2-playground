# Copyright 2026 nav2-playground maintainers
#
# Licensed under the Apache License, Version 2.0.

"""Generic experiment launch wrapper.

The benchmark runner chooses scenario YAML and params overlays. This file keeps
the launch surface stable for contributors while avoiding a custom simulator API.
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    playground_dir = get_package_share_directory("nav2_playground_bringup")
    backend_launch = LaunchConfiguration("backend_launch")
    map_file = LaunchConfiguration("map")
    params_file = LaunchConfiguration("params_file")

    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "backend_launch",
                default_value=os.path.join(playground_dir, "launch", "loopback_nav2.launch.py"),
                description="Launch file that provides the simulator and Nav2 stack.",
            ),
            DeclareLaunchArgument(
                "map",
                default_value=os.path.join(playground_dir, "maps", "empty_room", "map.yaml"),
                description="Map YAML file.",
            ),
            DeclareLaunchArgument(
                "params_file",
                default_value=os.path.join(playground_dir, "params", "nav2_base.yaml"),
                description="Nav2 params file after applying plugin overlays.",
            ),
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(backend_launch),
                launch_arguments={"map": map_file, "params_file": params_file}.items(),
            ),
        ]
    )

