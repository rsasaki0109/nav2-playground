"""Experiment runner and artifact writer."""

from __future__ import annotations

import csv
import json
import math
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from nav2_playground_eval.metrics.final_error import final_position_error
from nav2_playground_eval.metrics.path_length import path_length
from nav2_playground_eval.metrics.smoothness import cmd_vel_smoothness
from nav2_playground_eval.metrics.time_to_goal import estimate_time_to_goal
from nav2_playground_eval.reports.html_report import write_html_report
from nav2_playground_eval.reports.markdown_report import write_run_markdown


@dataclass(frozen=True)
class Runner:
    root: Path
    execution_mode: str = "metadata"

    def run(
        self,
        plugin_id: str,
        scenario: dict[str, Any],
        benchmark_id: str,
        seed: int,
        output_dir: Path,
    ) -> dict[str, Any]:
        if self.execution_mode == "ros":
            from nav2_playground_eval.ros_runner import run_ros_navigation

            return run_ros_navigation(
                root=self.root,
                plugin_id=plugin_id,
                scenario=scenario,
                benchmark_id=benchmark_id,
                seed=seed,
                output_dir=output_dir,
            )

        output_dir.mkdir(parents=True, exist_ok=True)
        result = self._metadata_result(plugin_id, scenario, benchmark_id, seed)
        metrics_path = output_dir / "metrics.json"
        metrics_path.write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        return result

    def _metadata_result(
        self,
        plugin_id: str,
        scenario: dict[str, Any],
        benchmark_id: str,
        seed: int,
    ) -> dict[str, Any]:
        start = scenario["task"]["start"]
        goals = scenario["task"]["goals"]
        points = [start, *goals]
        distance = path_length(points)
        timeout_s = float(scenario.get("runtime", {}).get("timeout_s", 90))

        speed = 0.3
        if "mppi" in plugin_id:
            speed = 0.35
        if "pg_pure_pursuit" in plugin_id:
            speed = 0.25

        time_to_goal = estimate_time_to_goal(distance, speed)
        timeout = time_to_goal > timeout_s
        expected_obstacle_failure = (
            plugin_id == "pg_straightline_planner" and "maze" in scenario["id"]
        )
        success = not timeout and not expected_obstacle_failure

        final_goal = goals[-1]
        final_error = 0.05 if success else final_position_error(start, final_goal)
        smoothness = cmd_vel_smoothness(plugin_id=plugin_id, distance_m=distance, seed=seed)
        max_cmd_speed = speed * (1.15 if "mppi" in plugin_id else 1.0)

        return {
            "schema_version": 1,
            "run": {
                "plugin_id": plugin_id,
                "scenario_id": scenario["id"],
                "benchmark_id": benchmark_id,
                "seed": seed,
                "ros_distro": "jazzy",
                "execution_mode": self.execution_mode,
                "started_at": datetime.now(UTC).isoformat(),
            },
            "outcome": {
                "success": success,
                "timeout": timeout,
                "error_code": None if success else "metadata_expected_failure",
            },
            "metrics": {
                "time_to_goal_s": round(time_to_goal, 3),
                "distance_traveled_m": round(distance, 3),
                "final_position_error_m": round(final_error, 3),
                "final_yaw_error_rad": 0.05 if success else math.pi,
                "mean_cmd_speed_mps": round(speed, 3),
                "max_cmd_speed_mps": round(max_cmd_speed, 3),
                "cmd_vel_smoothness": round(smoothness, 3),
                "recovery_count": 0,
            },
            "artifacts": {
                "summary_csv": "summary.csv",
                "report_html": "report.html",
                "report_md": "report.md",
                "run_md": "run.md",
            },
        }


def write_batch_artifacts(
    output_dir: Path,
    results: list[dict[str, Any]],
    benchmark_id: str,
    execution_mode: str,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    root_metrics: dict[str, Any]
    if len(results) == 1:
        root_metrics = results[0]
    else:
        root_metrics = {
            "schema_version": 1,
            "benchmark": {
                "id": benchmark_id,
                "execution_mode": execution_mode,
                "run_count": len(results),
            },
            "runs": results,
            "artifacts": {
                "summary_csv": "summary.csv",
                "report_html": "report.html",
                "report_md": "report.md",
                "run_md": "run.md",
            },
        }

    (output_dir / "metrics.json").write_text(
        json.dumps(root_metrics, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    write_summary_csv(output_dir / "summary.csv", results)
    write_html_report(output_dir)
    write_run_markdown(output_dir)
    print(f"Wrote {len(results)} run(s) to {output_dir}")


def write_summary_csv(path: Path, results: list[dict[str, Any]]) -> None:
    fields = [
        "plugin_id",
        "scenario_id",
        "benchmark_id",
        "seed",
        "execution_mode",
        "started_at",
        "success",
        "timeout",
        "error_code",
        "time_to_goal_s",
        "distance_traveled_m",
        "final_position_error_m",
        "final_yaw_error_rad",
        "mean_cmd_speed_mps",
        "max_cmd_speed_mps",
        "cmd_vel_smoothness",
        "recovery_count",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for result in results:
            run = result["run"]
            row = {
                "plugin_id": run["plugin_id"],
                "scenario_id": run["scenario_id"],
                "benchmark_id": run["benchmark_id"],
                "seed": run["seed"],
                "execution_mode": run.get("execution_mode", ""),
                "started_at": run.get("started_at", ""),
                "success": result["outcome"]["success"],
                "timeout": result["outcome"]["timeout"],
                "error_code": result["outcome"]["error_code"],
            }
            row.update(result["metrics"])
            writer.writerow(row)
