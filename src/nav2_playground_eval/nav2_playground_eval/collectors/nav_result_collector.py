"""Navigation result collector placeholder for ROS execution mode."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class NavResultCollector:
    success: bool = False
    error_code: str | None = None
    recovery_count: int = 0

