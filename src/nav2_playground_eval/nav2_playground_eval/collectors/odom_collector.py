"""Odom collector placeholder for ROS execution mode."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class OdomCollector:
    samples: list[dict[str, float]] = field(default_factory=list)

    def add_sample(self, stamp_s: float, x: float, y: float, yaw: float) -> None:
        self.samples.append({"stamp_s": stamp_s, "x": x, "y": y, "yaw": yaw})

