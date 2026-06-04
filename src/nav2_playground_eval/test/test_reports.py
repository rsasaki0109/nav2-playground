"""Tests for report aggregation and markdown/html generation."""

from __future__ import annotations

import csv
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from nav2_playground_eval.reports.aggregate import aggregate_by_plugin, execution_mode
from nav2_playground_eval.reports.html_report import write_html_report
from nav2_playground_eval.reports.markdown_report import write_run_markdown
from nav2_playground_eval.runner import write_summary_csv


def _row(plugin_id: str, success: bool, time_s: float, distance: float, final_err: float):
    return {
        "schema_version": 1,
        "run": {
            "plugin_id": plugin_id,
            "scenario_id": "static/empty_room_goal",
            "benchmark_id": "smoke",
            "seed": 0,
            "ros_distro": "jazzy",
            "execution_mode": "metadata",
            "started_at": "2026-05-22T00:00:00+00:00",
        },
        "outcome": {"success": success, "timeout": False, "error_code": None if success else "x"},
        "metrics": {
            "time_to_goal_s": time_s,
            "distance_traveled_m": distance,
            "final_position_error_m": final_err,
            "final_yaw_error_rad": 0.0,
            "mean_cmd_speed_mps": 0.3,
            "max_cmd_speed_mps": 0.4,
            "cmd_vel_smoothness": 0.5,
            "recovery_count": 0,
        },
    }


class AggregateTest(unittest.TestCase):
    def test_groups_by_plugin_and_computes_means(self):
        rows = [
            _row("a", True, 10.0, 1.0, 0.05),
            _row("a", False, 20.0, 2.0, 1.0),
            _row("b", True, 30.0, 3.0, 0.05),
        ]
        result = aggregate_by_plugin(rows)
        self.assertEqual([r["plugin_id"] for r in result], ["a", "b"])
        a, b = result
        self.assertEqual(a["runs"], 2)
        self.assertEqual(a["successes"], 1)
        self.assertEqual(a["success_rate"], 0.5)
        self.assertEqual(a["mean_time_to_goal_s"], 15.0)
        self.assertEqual(a["mean_distance_traveled_m"], 1.5)
        self.assertEqual(a["mean_final_position_error_m"], 0.525)
        self.assertEqual(b["runs"], 1)
        self.assertEqual(b["success_rate"], 1.0)

    def test_execution_mode_prefers_benchmark_block(self):
        data = {"benchmark": {"execution_mode": "ros"}, "runs": []}
        self.assertEqual(execution_mode(data, []), "ros")

    def test_execution_mode_falls_back_to_first_run(self):
        rows = [_row("a", True, 1.0, 1.0, 0.0)]
        self.assertEqual(execution_mode({"runs": rows}, rows), "metadata")


class RenderingTest(unittest.TestCase):
    def _write_metrics(self, tmp: Path, rows) -> None:
        data = {
            "schema_version": 1,
            "benchmark": {"id": "smoke", "execution_mode": "metadata", "run_count": len(rows)},
            "runs": rows,
        }
        (tmp / "metrics.json").write_text(json.dumps(data), encoding="utf-8")

    def test_markdown_and_html_contain_aggregate_section(self):
        with TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            rows = [
                _row("a", True, 5.0, 1.0, 0.0),
                _row("a", False, 5.0, 1.0, 1.0),
            ]
            self._write_metrics(tmp, rows)
            write_run_markdown(tmp)
            write_html_report(tmp)
            md = (tmp / "run.md").read_text(encoding="utf-8")
            html = (tmp / "report.html").read_text(encoding="utf-8")
            self.assertIn("Per-plugin aggregates", md)
            self.assertIn("Individual runs", md)
            self.assertIn("Execution mode", md)
            self.assertIn("Per-plugin aggregates", html)
            self.assertIn("Total runs: 2", html)

    def test_html_embeds_per_run_pngs_when_present(self):
        with TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            rows = [_row("a", True, 5.0, 1.0, 0.0)]
            self._write_metrics(tmp, rows)
            run_dir = tmp / "runs" / "a__static_empty_room_goal__seed0"
            run_dir.mkdir(parents=True)
            (run_dir / "trajectory.png").write_bytes(b"PNGPLACEHOLDER")
            (run_dir / "cmd_vel.png").write_bytes(b"PNGPLACEHOLDER")
            write_html_report(tmp)
            html = (tmp / "report.html").read_text(encoding="utf-8")
            self.assertIn("Visualisations", html)
            self.assertIn("runs/a__static_empty_room_goal__seed0/trajectory.png", html)
            self.assertIn("runs/a__static_empty_room_goal__seed0/cmd_vel.png", html)

    def test_html_omits_viz_section_when_no_pngs(self):
        with TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            rows = [_row("a", True, 5.0, 1.0, 0.0)]
            self._write_metrics(tmp, rows)
            write_html_report(tmp)
            html = (tmp / "report.html").read_text(encoding="utf-8")
            self.assertNotIn("Visualisations", html)


class SummaryCsvTest(unittest.TestCase):
    def test_summary_csv_includes_execution_mode_and_started_at(self) -> None:
        with TemporaryDirectory() as tmp_str:
            csv_path = Path(tmp_str) / "summary.csv"
            results = [
                _row("a", True, 5.0, 1.0, 0.0),
                _row("b", False, 9.0, 2.0, 0.4),
            ]
            write_summary_csv(csv_path, results)
            with csv_path.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["plugin_id"], "a")
            self.assertEqual(rows[0]["execution_mode"], "metadata")
            self.assertEqual(rows[0]["started_at"], "2026-05-22T00:00:00+00:00")
            self.assertEqual(rows[1]["plugin_id"], "b")
            self.assertEqual(rows[1]["success"], "False")


if __name__ == "__main__":
    unittest.main()
