"""Tests for tools/scripts/launch_loopback_for_scenario.py."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT_PATH = REPO_ROOT / "tools" / "scripts" / "launch_loopback_for_scenario.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("launch_loopback_for_scenario", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


launch_helper = _load_module()


def _write_scenario(scenarios_dir: Path, scenario_id: str, data: dict) -> Path:
    target = scenarios_dir / scenario_id
    target.mkdir(parents=True, exist_ok=True)
    path = target / "scenario.yaml"
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    return path


def _fake_root(tmp: Path, *, map_relative: str = "maps/empty_room/map.yaml") -> Path:
    map_path = tmp / "src" / "nav2_playground_bringup" / map_relative
    map_path.parent.mkdir(parents=True, exist_ok=True)
    map_path.write_text("dummy", encoding="utf-8")
    return tmp


class LaunchHelperTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.root = _fake_root(self.tmp)
        self.scenarios_dir = self.root / "scenarios"
        self.scenario = {
            "id": "static/empty_room_goal",
            "sim": {
                "backend": "loopback",
                "launch_package": "nav2_playground_bringup",
                "launch_file": "loopback_nav2.launch.py",
            },
            "map": {
                "package": "nav2_playground_bringup",
                "path": "maps/empty_room/map.yaml",
            },
            "task": {
                "start": {"x": 1.5, "y": -0.5, "yaw": 0.25},
                "goals": [{"x": 2.0, "y": 1.0, "yaw": 0.0}],
            },
        }
        _write_scenario(self.scenarios_dir, self.scenario["id"], self.scenario)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_resolve_map_prefers_source_tree(self) -> None:
        resolved = launch_helper.resolve_map_path(self.root, self.scenario)
        self.assertTrue(str(resolved).endswith("maps/empty_room/map.yaml"))
        self.assertTrue(resolved.exists())

    def test_build_command_threads_start_pose(self) -> None:
        map_path = launch_helper.resolve_map_path(self.root, self.scenario)
        command = launch_helper.build_command(self.scenario, map_path)
        self.assertEqual(command[0:4], ["ros2", "launch", "nav2_playground_bringup",
                                       "loopback_nav2.launch.py"])
        self.assertIn(f"map:={map_path}", command)
        self.assertIn("initial_x:=1.5", command)
        self.assertIn("initial_y:=-0.5", command)
        self.assertIn("initial_yaw:=0.25", command)

    def test_build_command_forwards_extra_args(self) -> None:
        map_path = launch_helper.resolve_map_path(self.root, self.scenario)
        command = launch_helper.build_command(self.scenario, map_path, ["use_rviz:=true"])
        self.assertEqual(command[-1], "use_rviz:=true")

    def test_main_exec_uses_resolved_command(self) -> None:
        captured: dict[str, list[str]] = {}

        def fake_exec(binary: str, argv) -> None:
            captured["binary"] = binary
            captured["argv"] = list(argv)

        rc = launch_helper.main(
            [self.scenario["id"], "use_rviz:=true"],
            exec_fn=fake_exec,
            root=self.root,
        )
        self.assertEqual(rc, 0)
        self.assertEqual(captured["binary"], "ros2")
        self.assertIn("initial_x:=1.5", captured["argv"])
        self.assertIn("use_rviz:=true", captured["argv"])

    def test_unknown_scenario_raises(self) -> None:
        with self.assertRaises(SystemExit):
            launch_helper.main(["does/not_exist"], root=self.root, exec_fn=lambda *_: None)

    def test_missing_sim_block_raises(self) -> None:
        broken = dict(self.scenario)
        broken.pop("sim")
        map_path = launch_helper.resolve_map_path(self.root, self.scenario)
        with self.assertRaisesRegex(SystemExit, "missing sim block"):
            launch_helper.build_command(broken, map_path)

    def test_missing_sim_launch_package_raises(self) -> None:
        broken = {**self.scenario, "sim": {**self.scenario["sim"], "launch_package": None}}
        map_path = launch_helper.resolve_map_path(self.root, self.scenario)
        with self.assertRaisesRegex(SystemExit, "sim.launch_package"):
            launch_helper.build_command(broken, map_path)

    def test_missing_map_path_raises(self) -> None:
        broken = {**self.scenario, "map": {"package": "nav2_playground_bringup"}}
        with self.assertRaisesRegex(SystemExit, "map.path"):
            launch_helper.resolve_map_path(self.root, broken)


if __name__ == "__main__":
    unittest.main()
