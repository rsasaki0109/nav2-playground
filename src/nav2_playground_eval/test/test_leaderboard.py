"""Tests for the cross-baseline leaderboard renderer."""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from nav2_playground_eval.reports.leaderboard import (
    aggregate_by_plugin_scenario,
    collect_baseline_rows,
    write_leaderboard,
)


def _row(plugin_id: str, scenario_id: str, success: bool, time_s: float, final_err: float):
    return {
        "schema_version": 1,
        "run": {
            "plugin_id": plugin_id,
            "scenario_id": scenario_id,
            "benchmark_id": "smoke",
            "seed": 0,
            "ros_distro": "jazzy",
            "execution_mode": "metadata",
            "started_at": "2026-05-22T00:00:00+00:00",
        },
        "outcome": {
            "success": success,
            "timeout": not success,
            "error_code": None if success else "timeout",
        },
        "metrics": {
            "time_to_goal_s": time_s,
            "distance_traveled_m": time_s * 0.3,
            "final_position_error_m": final_err,
            "final_yaw_error_rad": 0.0,
            "mean_cmd_speed_mps": 0.3,
            "max_cmd_speed_mps": 0.4,
            "cmd_vel_smoothness": 0.05,
            "recovery_count": 0,
        },
    }


def _write_batch(path: Path, runs: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {"benchmark": {"execution_mode": "metadata"}, "runs": runs}
    path.write_text(json.dumps(data), encoding="utf-8")


class CollectAndAggregateTest(unittest.TestCase):
    def test_collect_walks_nested_baselines(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_batch(
                root / "alpha" / "smoke" / "metrics.json",
                [_row("alpha", "static/empty_room_goal", True, 10.0, 0.05)],
            )
            _write_batch(
                root / "beta" / "smoke" / "metrics.json",
                [
                    _row("beta", "static/empty_room_goal", True, 12.0, 0.06),
                    _row("beta", "static/maze_small_goal", False, 60.0, 2.5),
                ],
            )

            rows, sources = collect_baseline_rows(root)

            self.assertEqual(len(rows), 3)
            self.assertEqual(len(sources), 2)
            scenarios = {r["run"]["scenario_id"] for r in rows}
            self.assertEqual(
                scenarios,
                {"static/empty_room_goal", "static/maze_small_goal"},
            )

    def test_aggregate_by_plugin_scenario_groups_correctly(self) -> None:
        rows = [
            _row("alpha", "s1", True, 10.0, 0.05),
            _row("alpha", "s1", True, 14.0, 0.05),
            _row("alpha", "s2", False, 60.0, 2.0),
            _row("beta", "s1", True, 11.0, 0.05),
        ]

        cells = aggregate_by_plugin_scenario(rows)

        index = {(c["plugin_id"], c["scenario_id"]): c for c in cells}
        self.assertEqual(index[("alpha", "s1")]["runs"], 2)
        self.assertEqual(index[("alpha", "s1")]["successes"], 2)
        self.assertEqual(index[("alpha", "s1")]["mean_time_to_goal_s"], 12.0)
        self.assertEqual(index[("alpha", "s2")]["success_rate"], 0.0)
        self.assertEqual(index[("beta", "s1")]["mean_final_position_error_m"], 0.05)


class WriteLeaderboardTest(unittest.TestCase):
    def test_writes_markdown_and_html_with_expected_content(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "baselines"
            output = root / "leaderboard"

            _write_batch(
                source / "alpha" / "smoke" / "metrics.json",
                [
                    _row("alpha", "static/empty_room_goal", True, 8.0, 0.05),
                    _row("alpha", "static/maze_small_goal", True, 14.0, 0.05),
                ],
            )
            _write_batch(
                source / "beta" / "smoke" / "metrics.json",
                [
                    _row("beta", "static/empty_room_goal", True, 12.0, 0.05),
                    _row("beta", "static/maze_small_goal", False, 60.0, 2.0),
                ],
            )

            row_count, sources = write_leaderboard(source, output)
            self.assertEqual(row_count, 4)
            self.assertEqual(len(sources), 2)

            md = (output / "leaderboard.md").read_text(encoding="utf-8")
            html = (output / "leaderboard.html").read_text(encoding="utf-8")

            self.assertIn("# Leaderboard", md)
            self.assertIn("`alpha`", md)
            self.assertIn("`beta`", md)
            self.assertIn("static/empty_room_goal", md)
            self.assertIn("nav2-playground leaderboard", html)
            self.assertIn("alpha", html)
            self.assertIn("0.50 (1/2)", md)
            alpha_idx = md.find("`alpha`")
            beta_idx = md.find("`beta`")
            self.assertLess(alpha_idx, beta_idx)

    def test_raises_when_no_metrics_found(self) -> None:
        with TemporaryDirectory() as tmp:
            empty = Path(tmp) / "baselines"
            empty.mkdir()
            with self.assertRaises(FileNotFoundError):
                write_leaderboard(empty, Path(tmp) / "out")


if __name__ == "__main__":
    unittest.main()
