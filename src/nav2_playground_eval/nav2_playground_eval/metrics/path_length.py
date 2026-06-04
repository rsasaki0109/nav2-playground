"""Path length metric helpers."""

from __future__ import annotations

import math
from typing import Any


def path_length(points: list[dict[str, Any]]) -> float:
    total = 0.0
    for current, nxt in zip(points, points[1:], strict=False):
        total += math.hypot(
            float(nxt["x"]) - float(current["x"]),
            float(nxt["y"]) - float(current["y"]),
        )
    return total
