"""Tests for the baseline-vs-candidate diff renderer."""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from nav2_playground_eval.reports.diff import (
    compute_diff_cells,
    write_diff,
)
from nav2_playground_eval.reports.leaderboard import aggregate_by_plugin_scenario


def _row(plugin_id: str, scenario_id: str, success: bool, time_s: float, final_err: float):
    return {
        "schema_version": 1,
        "run": {
            "plugin_id": plugin_id,
            "scenario_id": scenario_id,
            "benchmark_id": "smoke",
            "seed": 0,
            "ros_distro": "jazzy",
            "execution_mode": "ros",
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
    data = {"benchmark": {"execution_mode": "ros"}, "runs": runs}
    path.write_text(json.dumps(data), encoding="utf-8")


class ComputeDiffTest(unittest.TestCase):
    def test_paired_diff_flags_regressions_and_improvements(self) -> None:
        base = aggregate_by_plugin_scenario(
            [
                _row("alpha", "s1", True, 10.0, 0.05),
                _row("alpha", "s2", True, 12.0, 0.05),
            ]
        )
        cand = aggregate_by_plugin_scenario(
            [
                # alpha/s1: time regressed, success stable
                _row("alpha", "s1", True, 14.0, 0.05),
                # alpha/s2: success dropped (regression)
                _row("alpha", "s2", False, 60.0, 2.0),
            ]
        )

        paired, only_base, only_cand = compute_diff_cells(base, cand)

        self.assertEqual([], only_base)
        self.assertEqual([], only_cand)
        self.assertEqual(2, len(paired))

        by_pair = {(p["plugin_id"], p["scenario_id"]): p for p in paired}

        s1 = by_pair[("alpha", "s1")]
        self.assertAlmostEqual(s1["deltas"]["mean_time_to_goal_s"], 4.0)
        self.assertTrue(s1["regressions"]["mean_time_to_goal_s"])
        self.assertFalse(s1["regressions"]["success_rate"])
        self.assertTrue(s1["any_regression"])

        s2 = by_pair[("alpha", "s2")]
        self.assertAlmostEqual(s2["deltas"]["success_rate"], -1.0)
        self.assertTrue(s2["regressions"]["success_rate"])
        self.assertTrue(s2["any_regression"])

    def test_only_baseline_and_candidate_pairs_are_split(self) -> None:
        base = aggregate_by_plugin_scenario([_row("alpha", "s1", True, 10.0, 0.05)])
        cand = aggregate_by_plugin_scenario([_row("beta", "s1", True, 8.0, 0.05)])

        paired, only_base, only_cand = compute_diff_cells(base, cand)

        self.assertEqual([], paired)
        self.assertEqual(1, len(only_base))
        self.assertEqual("alpha", only_base[0]["plugin_id"])
        self.assertEqual(1, len(only_cand))
        self.assertEqual("beta", only_cand[0]["plugin_id"])


class WriteDiffTest(unittest.TestCase):
    def test_write_diff_produces_files_with_expected_summary(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            base_dir = root / "base"
            cand_dir = root / "cand"
            out_dir = root / "out"

            _write_batch(
                base_dir / "alpha" / "smoke" / "metrics.json",
                [
                    _row("alpha", "s1", True, 10.0, 0.05),
                    _row("alpha", "s2", True, 12.0, 0.05),
                ],
            )
            _write_batch(
                cand_dir / "alpha" / "smoke" / "metrics.json",
                [
                    _row("alpha", "s1", True, 14.0, 0.05),  # time regression
                    _row("alpha", "s2", False, 60.0, 2.0),  # success regression
                ],
            )

            summary = write_diff(base_dir, cand_dir, out_dir)

            self.assertEqual(summary["paired_pairs"], 2)
            self.assertEqual(summary["regressed_pairs"], 2)
            self.assertEqual(summary["only_in_baseline"], 0)
            self.assertEqual(summary["only_in_candidate"], 0)

            md = (out_dir / "diff.md").read_text(encoding="utf-8")
            html = (out_dir / "diff.html").read_text(encoding="utf-8")
            self.assertIn("Baseline vs Candidate Diff", md)
            self.assertIn("⚠", md)
            self.assertIn("regression", html)

    def test_missing_baseline_raises(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            empty = root / "empty"
            cand = root / "cand"
            empty.mkdir()
            _write_batch(
                cand / "alpha" / "smoke" / "metrics.json",
                [_row("alpha", "s1", True, 10.0, 0.05)],
            )
            with self.assertRaises(FileNotFoundError):
                write_diff(empty, cand, root / "out")


if __name__ == "__main__":
    unittest.main()
