"""Render a trajectory PNG from a per-run trajectory.csv.

Matplotlib is imported lazily so the package keeps importing in
ROS-free environments. ``render_trajectory`` is best-effort: when the
CSV is missing or matplotlib is unavailable it raises a specific
exception the CLI can downgrade to a warning.
"""

from __future__ import annotations

import csv
from pathlib import Path


class TrajectoryMissingError(FileNotFoundError):
    """Raised when trajectory.csv is missing for a run directory."""


class MatplotlibUnavailableError(RuntimeError):
    """Raised when matplotlib cannot be imported."""


def _load_xy(csv_path: Path) -> tuple[list[float], list[float]]:
    xs: list[float] = []
    ys: list[float] = []
    with csv_path.open("r", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            xs.append(float(row["x"]))
            ys.append(float(row["y"]))
    return xs, ys


def render_trajectory(run_dir: Path, output_png: Path | None = None) -> Path:
    """Plot trajectory.csv into trajectory.png inside the run directory.

    ``run_dir`` should contain ``trajectory.csv``. Returns the path of
    the written PNG. ``output_png`` overrides the default location.
    """

    run_dir = Path(run_dir)
    csv_path = run_dir / "trajectory.csv"
    if not csv_path.exists():
        raise TrajectoryMissingError(csv_path)

    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise MatplotlibUnavailableError("matplotlib is required for trajectory rendering") from exc

    xs, ys = _load_xy(csv_path)
    if not xs:
        raise TrajectoryMissingError(csv_path)

    target = Path(output_png) if output_png is not None else run_dir / "trajectory.png"
    fig, ax = plt.subplots(figsize=(5.5, 5.5))
    ax.plot(xs, ys, color="#1f77b4", linewidth=1.5, label="odom path")
    ax.scatter([xs[0]], [ys[0]], color="#2ca02c", s=40, label="start", zorder=3)
    ax.scatter([xs[-1]], [ys[-1]], color="#d62728", s=40, label="end", zorder=3)
    ax.set_xlabel("x [m]")
    ax.set_ylabel("y [m]")
    ax.set_aspect("equal", adjustable="datalim")
    ax.set_title(f"trajectory: {run_dir.name}")
    ax.grid(True, linestyle=":", alpha=0.5)
    ax.legend(loc="best", fontsize=8)
    fig.tight_layout()
    fig.savefig(target, dpi=120)
    plt.close(fig)
    return target
