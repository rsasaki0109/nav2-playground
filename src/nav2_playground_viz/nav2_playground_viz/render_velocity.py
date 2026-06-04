"""Render a velocity PNG from a per-run cmd_vel.csv."""

from __future__ import annotations

import csv
from pathlib import Path

from nav2_playground_viz.render_trajectory import (
    MatplotlibUnavailableError,
)


class CmdVelMissingError(FileNotFoundError):
    """Raised when cmd_vel.csv is missing for a run directory."""


def _load_samples(csv_path: Path) -> tuple[list[float], list[float], list[float]]:
    ts: list[float] = []
    linear: list[float] = []
    angular: list[float] = []
    with csv_path.open("r", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            ts.append(float(row["t"]))
            linear.append(float(row["linear_x"]))
            angular.append(float(row["angular_z"]))
    return ts, linear, angular


def render_velocity(run_dir: Path, output_png: Path | None = None) -> Path:
    """Plot cmd_vel.csv into cmd_vel.png inside the run directory."""

    run_dir = Path(run_dir)
    csv_path = run_dir / "cmd_vel.csv"
    if not csv_path.exists():
        raise CmdVelMissingError(csv_path)

    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise MatplotlibUnavailableError("matplotlib is required for velocity rendering") from exc

    ts, linear, angular = _load_samples(csv_path)
    if not ts:
        raise CmdVelMissingError(csv_path)

    target = Path(output_png) if output_png is not None else run_dir / "cmd_vel.png"
    fig, (ax_linear, ax_angular) = plt.subplots(2, 1, figsize=(7.0, 4.5), sharex=True)
    ax_linear.plot(ts, linear, color="#1f77b4", linewidth=1.2)
    ax_linear.set_ylabel("linear.x [m/s]")
    ax_linear.grid(True, linestyle=":", alpha=0.5)
    ax_angular.plot(ts, angular, color="#ff7f0e", linewidth=1.2)
    ax_angular.set_ylabel("angular.z [rad/s]")
    ax_angular.set_xlabel("t [s]")
    ax_angular.grid(True, linestyle=":", alpha=0.5)
    fig.suptitle(f"cmd_vel: {run_dir.name}")
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(target, dpi=120)
    plt.close(fig)
    return target
