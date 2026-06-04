"""Per-plugin aggregation helpers shared between Markdown and HTML reports."""

from __future__ import annotations

from collections import OrderedDict
from typing import Any


def flatten_results(data: dict[str, Any]) -> list[dict[str, Any]]:
    if "runs" in data:
        return list(data["runs"])
    if "run" in data:
        return [data]
    return []


def execution_mode(data: dict[str, Any], rows: list[dict[str, Any]]) -> str:
    benchmark_block = data.get("benchmark")
    if isinstance(benchmark_block, dict) and benchmark_block.get("execution_mode"):
        return str(benchmark_block["execution_mode"])
    if rows:
        return str(rows[0]["run"].get("execution_mode", "unknown"))
    return "unknown"


def aggregate_by_plugin(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Group rows by plugin_id and compute success/time/error/distance summaries."""

    groups: OrderedDict[str, list[dict[str, Any]]] = OrderedDict()
    for result in rows:
        plugin_id = result["run"]["plugin_id"]
        groups.setdefault(plugin_id, []).append(result)

    summary: list[dict[str, Any]] = []
    for plugin_id, group in groups.items():
        total = len(group)
        successes = sum(1 for r in group if r["outcome"]["success"])
        timeouts = sum(1 for r in group if r["outcome"].get("timeout"))
        success_rate = successes / total if total else 0.0
        mean_time = _mean(r["metrics"].get("time_to_goal_s", 0.0) for r in group)
        mean_distance = _mean(r["metrics"].get("distance_traveled_m", 0.0) for r in group)
        mean_final_error = _mean(r["metrics"].get("final_position_error_m", 0.0) for r in group)
        mean_smoothness = _mean(r["metrics"].get("cmd_vel_smoothness", 0.0) for r in group)
        summary.append(
            {
                "plugin_id": plugin_id,
                "runs": total,
                "successes": successes,
                "timeouts": timeouts,
                "success_rate": round(success_rate, 3),
                "mean_time_to_goal_s": round(mean_time, 3),
                "mean_distance_traveled_m": round(mean_distance, 3),
                "mean_final_position_error_m": round(mean_final_error, 3),
                "mean_cmd_vel_smoothness": round(mean_smoothness, 3),
            }
        )
    return summary


def _mean(values) -> float:
    items = [float(v) for v in values]
    return sum(items) / len(items) if items else 0.0
