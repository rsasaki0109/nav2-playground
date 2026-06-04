"""Thin future wrapper around Nav2 Simple Commander.

The metadata runner does not import ROS modules. ROS execution mode should use
this module so the CLI can remain importable in lightweight validation jobs.
"""

from __future__ import annotations


class CommanderUnavailable(RuntimeError):
    """Raised when Nav2 Simple Commander cannot be imported."""


def load_basic_navigator():
    try:
        from nav2_simple_commander.robot_navigator import BasicNavigator
    except ImportError as exc:
        raise CommanderUnavailable("nav2_simple_commander is not available") from exc
    return BasicNavigator

