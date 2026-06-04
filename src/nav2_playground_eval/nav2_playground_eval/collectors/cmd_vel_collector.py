"""cmd_vel collector placeholder for ROS execution mode."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class CmdVelCollector:
    samples: list[dict[str, float]] = field(default_factory=list)

    def add_sample(self, stamp_s: float, linear_x: float, angular_z: float) -> None:
        self.samples.append(
            {"stamp_s": stamp_s, "linear_x": linear_x, "angular_z": angular_z}
        )

