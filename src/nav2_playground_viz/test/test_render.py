"""Tests for trajectory and velocity rendering."""

from __future__ import annotations

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


class RenderTest(unittest.TestCase):
    def test_render_trajectory_writes_png(self) -> None:
        try:
            import matplotlib  # noqa: F401
        except ImportError:
            self.skipTest("matplotlib not installed")
        from nav2_playground_viz.render_trajectory import (
            TrajectoryMissingError,
            render_trajectory,
        )

        with TemporaryDirectory() as tmp:
            run_dir = Path(tmp)
            (run_dir / "trajectory.csv").write_text(
                "x,y\n0.0,0.0\n0.5,0.0\n1.0,0.3\n1.5,0.6\n2.0,1.0\n",
                encoding="utf-8",
            )
            output = render_trajectory(run_dir)
            self.assertTrue(output.exists())
            self.assertGreater(output.stat().st_size, 200)

            empty_dir = run_dir / "no_csv"
            empty_dir.mkdir()
            with self.assertRaises(TrajectoryMissingError):
                render_trajectory(empty_dir)

    def test_render_velocity_writes_png(self) -> None:
        try:
            import matplotlib  # noqa: F401
        except ImportError:
            self.skipTest("matplotlib not installed")
        from nav2_playground_viz.render_velocity import (
            CmdVelMissingError,
            render_velocity,
        )

        with TemporaryDirectory() as tmp:
            run_dir = Path(tmp)
            (run_dir / "cmd_vel.csv").write_text(
                "t,linear_x,angular_z\n0.0,0.0,0.0\n0.1,0.1,0.0\n0.2,0.2,0.05\n0.3,0.25,-0.05\n",
                encoding="utf-8",
            )
            output = render_velocity(run_dir)
            self.assertTrue(output.exists())
            self.assertGreater(output.stat().st_size, 200)

            empty_dir = run_dir / "no_csv"
            empty_dir.mkdir()
            with self.assertRaises(CmdVelMissingError):
                render_velocity(empty_dir)


if __name__ == "__main__":
    unittest.main()
