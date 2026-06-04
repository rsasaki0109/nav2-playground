"""Final pose error metric helpers."""

from __future__ import annotations

import math
from typing import Any


def final_position_error(start: dict[str, Any], goal: dict[str, Any]) -> float:
    return math.hypot(float(goal["x"]) - float(start["x"]), float(goal["y"]) - float(start["y"]))

