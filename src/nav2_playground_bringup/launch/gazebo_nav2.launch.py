# Copyright 2026 nav2-playground maintainers
#
# Licensed under the Apache License, Version 2.0.

"""Placeholder Gazebo entry point for nightly-only scenarios."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, LogInfo
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    world = LaunchConfiguration("world")
    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "world",
                default_value="",
                description="Gazebo world file for a dynamic scenario.",
            ),
            LogInfo(
                msg=[
                    "Gazebo integration is intentionally outside MVP PR CI. ",
                    "Requested world: ",
                    world,
                ]
            ),
        ]
    )

