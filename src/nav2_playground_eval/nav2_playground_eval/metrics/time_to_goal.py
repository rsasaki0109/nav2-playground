"""Time-to-goal metric helpers."""

from __future__ import annotations


def estimate_time_to_goal(distance_m: float, mean_speed_mps: float) -> float:
    if mean_speed_mps <= 0:
        return float("inf")
    return distance_m / mean_speed_mps

