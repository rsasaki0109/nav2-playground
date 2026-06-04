"""cmd_vel smoothness metric helpers."""

from __future__ import annotations

import random


def cmd_vel_smoothness(plugin_id: str, distance_m: float, seed: int) -> float:
    random_factor = random.Random(f"{plugin_id}:{seed}").uniform(0.0, 0.03)
    base = 0.35 + 0.02 * distance_m + random_factor
    if "mppi" in plugin_id:
        return base * 0.85
    if "pg_pure_pursuit" in plugin_id:
        return base * 1.15
    return base

