# Copyright 2026 nav2-playground maintainers
#
# Licensed under the Apache License, Version 2.0.

"""Launch Nav2 with the Nav2 loopback simulator for lightweight experiments."""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    bringup_dir = get_package_share_directory("nav2_bringup")
    playground_dir = get_package_share_directory("nav2_playground_bringup")

    map_file = LaunchConfiguration("map")
    params_file = LaunchConfiguration("params_file")
    rviz_config_file = LaunchConfiguration("rviz_config_file")
    use_rviz = LaunchConfiguration("use_rviz")
    initial_x = LaunchConfiguration("initial_x")
    initial_y = LaunchConfiguration("initial_y")
    initial_yaw = LaunchConfiguration("initial_yaw")

    loopback_launch = os.path.join(bringup_dir, "launch", "tb3_loopback_simulation.launch.py")

    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "map",
                default_value=os.path.join(playground_dir, "maps", "empty_room", "map.yaml"),
                description="Map YAML file.",
            ),
            DeclareLaunchArgument(
                "params_file",
                default_value=os.path.join(playground_dir, "params", "nav2_base.yaml"),
                description="Nav2 params file.",
            ),
            DeclareLaunchArgument(
                "rviz_config_file",
                default_value=os.path.join(playground_dir, "rviz", "nav2_playground.rviz"),
                description="RViz config file.",
            ),
            DeclareLaunchArgument(
                "use_rviz",
                default_value="false",
                description="Whether to launch RViz.",
            ),
            DeclareLaunchArgument(
                "initial_x",
                default_value="0.0",
                description="Initial robot pose x in map frame.",
            ),
            DeclareLaunchArgument(
                "initial_y",
                default_value="0.0",
                description="Initial robot pose y in map frame.",
            ),
            DeclareLaunchArgument(
                "initial_yaw",
                default_value="0.0",
                description="Initial robot yaw in map frame.",
            ),
            Node(
                package="nav2_playground_bringup",
                executable="publish_initial_pose.py",
                name="initial_pose_publisher",
                output="screen",
                parameters=[
                    {
                        "frame_id": "map",
                        "x": ParameterValue(initial_x, value_type=float),
                        "y": ParameterValue(initial_y, value_type=float),
                        "yaw": ParameterValue(initial_yaw, value_type=float),
                        "publish_count": 60,
                        "publish_period_s": 0.2,
                    }
                ],
            ),
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(loopback_launch),
                launch_arguments={
                    "map": map_file,
                    "params_file": params_file,
                    "rviz_config_file": rviz_config_file,
                    "use_rviz": use_rviz,
                    "use_robot_state_pub": "true",
                    "use_composition": "True",
                    "autostart": "true",
                }.items(),
            ),
        ]
    )
