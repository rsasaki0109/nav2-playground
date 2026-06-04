#!/usr/bin/env python3
# Copyright 2026 nav2-playground maintainers
#
# Licensed under the Apache License, Version 2.0.

"""Launch the Nav2 loopback bringup using a scenario YAML.

The scenario file selects the launch package, map, and initial pose.
This script keeps the Makefile target trivial and gives docs a single
entry point that mirrors how ``ros_runner`` starts the same launch.
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
SCENARIOS_DIR = REPO_ROOT / "scenarios"


def _load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise SystemExit(f"{path} must contain a YAML mapping")
    return data


def resolve_scenario_path(scenario_id: str, scenarios_dir: Path = SCENARIOS_DIR) -> Path:
    candidate = scenarios_dir / scenario_id / "scenario.yaml"
    if not candidate.is_file():
        raise SystemExit(f"scenario not found: {candidate}")
    return candidate


def _require_field(scenario_id: str, block: str, field: str, value: Any) -> Any:
    if value in (None, ""):
        raise SystemExit(
            f"scenario {scenario_id}: missing required field {block}.{field}; "
            "run `make validate` for details"
        )
    return value


def resolve_map_path(root: Path, scenario: dict[str, Any]) -> Path:
    scenario_id = scenario.get("id", "<unknown>")
    map_info = scenario.get("map")
    if not isinstance(map_info, dict):
        raise SystemExit(f"scenario {scenario_id}: missing map block")
    path_value = _require_field(scenario_id, "map", "path", map_info.get("path"))
    package = _require_field(scenario_id, "map", "package", map_info.get("package"))
    candidate = Path(path_value)
    if candidate.is_absolute():
        return candidate
    source_path = root / "src" / package / candidate
    if source_path.exists():
        return source_path
    install_path = root / "install" / package / "share" / package / candidate
    if install_path.exists():
        return install_path
    return source_path


def build_command(
    scenario: dict[str, Any],
    map_path: Path,
    extra_args: Sequence[str] = (),
) -> list[str]:
    scenario_id = scenario.get("id", "<unknown>")
    sim = scenario.get("sim")
    if not isinstance(sim, dict):
        raise SystemExit(f"scenario {scenario_id}: missing sim block")
    launch_package = _require_field(scenario_id, "sim", "launch_package", sim.get("launch_package"))
    launch_file = _require_field(scenario_id, "sim", "launch_file", sim.get("launch_file"))
    start = scenario.get("task", {}).get("start") or {"x": 0.0, "y": 0.0, "yaw": 0.0}
    command = [
        "ros2",
        "launch",
        str(launch_package),
        str(launch_file),
        f"map:={map_path}",
        f"initial_x:={float(start.get('x', 0.0))}",
        f"initial_y:={float(start.get('y', 0.0))}",
        f"initial_yaw:={float(start.get('yaw', 0.0))}",
    ]
    command.extend(extra_args)
    return command


def main(
    argv: Sequence[str] | None = None,
    *,
    exec_fn: Callable[[str, Sequence[str]], None] | None = None,
    root: Path | None = None,
) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "scenario",
        help="Scenario id (e.g. static/empty_room_goal), resolved under scenarios/.",
    )
    parser.add_argument(
        "launch_args",
        nargs=argparse.REMAINDER,
        help="Additional 'key:=value' args forwarded to ros2 launch.",
    )
    args = parser.parse_args(argv)

    repo_root = root or REPO_ROOT
    scenario_path = resolve_scenario_path(args.scenario, repo_root / "scenarios")
    scenario = _load_yaml(scenario_path)
    map_path = resolve_map_path(repo_root, scenario)
    command = build_command(scenario, map_path, args.launch_args)

    print(f"[launch-loopback] scenario={args.scenario}", file=sys.stderr)
    print(f"[launch-loopback] map={map_path}", file=sys.stderr)
    print(f"[launch-loopback] exec: {' '.join(command)}", file=sys.stderr)

    runner = exec_fn or (lambda binary, full_argv: os.execvp(binary, list(full_argv)))
    runner(command[0], command)
    return 0


if __name__ == "__main__":
    sys.exit(main())
