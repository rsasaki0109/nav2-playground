"""Tests for nav2_playground_eval.cli scenario-field validation."""

from __future__ import annotations

import unittest
from pathlib import Path

from nav2_playground_eval.cli import _validate_scenario_fields


def _good_scenario() -> dict:
    return {
        "id": "static/empty_room_goal",
        "sim": {
            "backend": "loopback",
            "launch_package": "nav2_playground_bringup",
            "launch_file": "loopback_nav2.launch.py",
        },
        "map": {"package": "nav2_playground_bringup", "path": "maps/empty_room/map.yaml"},
        "task": {
            "type": "navigate_to_pose",
            "start": {"x": 0.0, "y": 0.0, "yaw": 0.0},
            "goals": [{"x": 2.0, "y": 1.0, "yaw": 0.0}],
        },
    }


class ScenarioFieldValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.path = Path("scenarios/static/empty_room_goal/scenario.yaml")

    def test_good_scenario_returns_no_errors(self) -> None:
        self.assertEqual(_validate_scenario_fields("static/empty_room_goal", self.path,
                                                   _good_scenario()), [])

    def test_missing_sim_block(self) -> None:
        data = _good_scenario()
        del data["sim"]
        errors = _validate_scenario_fields("s", self.path, data)
        self.assertTrue(any("missing sim block" in e for e in errors))

    def test_missing_sim_launch_file(self) -> None:
        data = _good_scenario()
        del data["sim"]["launch_file"]
        errors = _validate_scenario_fields("s", self.path, data)
        self.assertTrue(any("missing sim.launch_file" in e for e in errors))

    def test_missing_map_path(self) -> None:
        data = _good_scenario()
        del data["map"]["path"]
        errors = _validate_scenario_fields("s", self.path, data)
        self.assertTrue(any("missing map.path" in e for e in errors))

    def test_missing_task_block(self) -> None:
        data = _good_scenario()
        del data["task"]
        errors = _validate_scenario_fields("s", self.path, data)
        self.assertTrue(any("missing task block" in e for e in errors))

    def test_missing_task_start_axis(self) -> None:
        data = _good_scenario()
        del data["task"]["start"]["yaw"]
        errors = _validate_scenario_fields("s", self.path, data)
        self.assertTrue(any("missing task.start.yaw" in e for e in errors))

    def test_missing_task_goals(self) -> None:
        data = _good_scenario()
        data["task"]["goals"] = []
        errors = _validate_scenario_fields("s", self.path, data)
        self.assertTrue(any("missing task.goals" in e for e in errors))

    def test_malformed_goal_entry(self) -> None:
        data = _good_scenario()
        data["task"]["goals"] = [{"x": 2.0, "y": 1.0}]
        errors = _validate_scenario_fields("s", self.path, data)
        self.assertTrue(any("task.goals[0] missing yaw" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
