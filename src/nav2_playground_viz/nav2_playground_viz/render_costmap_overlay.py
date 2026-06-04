"""Costmap overlay rendering entry point placeholder."""

from __future__ import annotations

from pathlib import Path


def render_costmap_overlay(metrics_json: Path, output_png: Path) -> None:
    raise NotImplementedError(
        f"Costmap overlay rendering is not implemented yet: {metrics_json} -> {output_png}"
    )

