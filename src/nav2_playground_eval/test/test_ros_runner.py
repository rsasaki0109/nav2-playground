"""Tests for the failure-safe behaviour of the ROS runner."""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from nav2_playground_eval.commander import CommanderUnavailable

from nav2_playground_eval import ros_runner

SCENARIO = {
    "id": "static/empty_room_goal",
    "sim": {
        "backend": "loopback",
        "launch_package": "nav2_playground_bringup",
        "launch_file": "loopback_nav2.launch.py",
    },
    "map": {"package": "nav2_playground_bringup", "path": "maps/empty_room/map.yaml"},
    "task": {
        "start": {"x": 0.0, "y": 0.0, "yaw": 0.0},
        "goals": [{"x": 2.0, "y": 1.0, "yaw": 0.0}],
    },
    "runtime": {"timeout_s": 5},
}


class ClassifyErrorTest(unittest.TestCase):
    def test_timeout_maps_to_timeout_code(self):
        self.assertEqual(ros_runner._classify_error(TimeoutError("x")), "timeout")

    def test_missing_dependency_maps_to_missing_dependency(self):
        self.assertEqual(
            ros_runner._classify_error(FileNotFoundError("x")),
            "missing_dependency",
        )

    def test_commander_unavailable_maps_to_commander_unavailable(self):
        self.assertEqual(
            ros_runner._classify_error(CommanderUnavailable("x")),
            "commander_unavailable",
        )

    def test_generic_runtime_maps_to_launch_failed(self):
        self.assertEqual(ros_runner._classify_error(RuntimeError("x")), "launch_failed")


class FailureResultTest(unittest.TestCase):
    def test_failure_result_has_required_metric_fields(self):
        result = ros_runner._failure_result(
            plugin_id="pg_straightline_planner",
            scenario=SCENARIO,
            benchmark_id="smoke",
            seed=0,
            error_code="missing_dependency",
            message="ros2 command not found",
        )
        self.assertFalse(result["outcome"]["success"])
        self.assertEqual(result["outcome"]["error_code"], "missing_dependency")
        self.assertEqual(result["outcome"]["message"], "ros2 command not found")
        for key in (
            "time_to_goal_s",
            "distance_traveled_m",
            "final_position_error_m",
            "final_yaw_error_rad",
            "mean_cmd_speed_mps",
            "max_cmd_speed_mps",
            "cmd_vel_smoothness",
            "recovery_count",
        ):
            self.assertIn(key, result["metrics"])
        self.assertEqual(result["run"]["execution_mode"], "ros")


class RunRosNavigationWritesFailureMetrics(unittest.TestCase):
    def test_missing_params_overlay_still_writes_metrics(self):
        with TemporaryDirectory() as tmp:
            output_dir = Path(tmp) / "run"
            with mock.patch.object(
                ros_runner,
                "_write_nav2_params",
                side_effect=FileNotFoundError("params overlay missing for fake"),
            ):
                result = ros_runner.run_ros_navigation(
                    root=Path("/nonexistent"),
                    plugin_id="fake",
                    scenario=SCENARIO,
                    benchmark_id="smoke",
                    seed=0,
                    output_dir=output_dir,
                )

            metrics_path = output_dir / "metrics.json"
            self.assertTrue(metrics_path.exists())
            on_disk = json.loads(metrics_path.read_text(encoding="utf-8"))
            self.assertEqual(on_disk, result)
            self.assertFalse(result["outcome"]["success"])
            self.assertEqual(result["outcome"]["error_code"], "missing_dependency")
            self.assertIn("params overlay missing", result["outcome"]["message"])
            self.assertEqual(result["artifacts"]["launch_log"], "launch.log")


if __name__ == "__main__":
    unittest.main()
