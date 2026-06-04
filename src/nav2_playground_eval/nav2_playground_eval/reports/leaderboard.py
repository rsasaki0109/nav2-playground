"""Cross-baseline leaderboard renderer.

Reads every ``metrics.json`` under a baseline tree (default
``results/baselines/<plugin>/<benchmark>/metrics.json``) and renders a
plugin x scenario comparison plus a per-plugin aggregate.

Stays compatible with the project rule "Do not introduce a single scalar
leaderboard score in the MVP": every output is a metric vector, sorted by
success rate then by mean time-to-goal as a soft tiebreaker.
"""

from __future__ import annotations

import html
import json
import math
from collections import OrderedDict
from pathlib import Path
from typing import Any

from nav2_playground_eval.reports.aggregate import (
    aggregate_by_plugin,
    flatten_results,
)


def collect_baseline_rows(source_dir: Path) -> tuple[list[dict[str, Any]], list[Path]]:
    """Walk source_dir for metrics.json files and return their flattened rows."""

    rows: list[dict[str, Any]] = []
    sources: list[Path] = []
    for metrics_path in sorted(source_dir.glob("**/metrics.json")):
        if metrics_path.parent.name == "runs" or "runs" in metrics_path.parent.parts[-2:-1]:
            # Skip per-run nested files — only ingest the batch-level metrics.json.
            continue
        try:
            data = json.loads(metrics_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        batch_rows = flatten_results(data)
        if not batch_rows:
            continue
        rows.extend(batch_rows)
        sources.append(metrics_path)
    return rows, sources


def aggregate_by_plugin_scenario(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Group rows by (plugin_id, scenario_id) and compute means."""

    groups: OrderedDict[tuple[str, str], list[dict[str, Any]]] = OrderedDict()
    for result in rows:
        key = (result["run"]["plugin_id"], result["run"]["scenario_id"])
        groups.setdefault(key, []).append(result)

    cells: list[dict[str, Any]] = []
    for (plugin_id, scenario_id), group in groups.items():
        total = len(group)
        successes = sum(1 for r in group if r["outcome"]["success"])
        timeouts = sum(1 for r in group if r["outcome"].get("timeout"))
        modes = sorted({str(r["run"].get("execution_mode", "")) for r in group if r["run"].get("execution_mode")})
        cells.append(
            {
                "plugin_id": plugin_id,
                "scenario_id": scenario_id,
                "runs": total,
                "successes": successes,
                "timeouts": timeouts,
                "success_rate": round(successes / total if total else 0.0, 3),
                "mean_time_to_goal_s": round(_mean(r["metrics"].get("time_to_goal_s", 0.0) for r in group), 3),
                "mean_distance_traveled_m": round(_mean(r["metrics"].get("distance_traveled_m", 0.0) for r in group), 3),
                "mean_final_position_error_m": round(
                    _mean(r["metrics"].get("final_position_error_m", 0.0) for r in group), 3
                ),
                "mean_cmd_vel_smoothness": round(_mean(r["metrics"].get("cmd_vel_smoothness", 0.0) for r in group), 4),
                "execution_modes": modes,
            }
        )
    return cells


def _plugin_order(plugin_aggregates: list[dict[str, Any]]) -> list[str]:
    """Order plugins by (-success_rate, mean_time_to_goal, plugin_id)."""

    def key(agg: dict[str, Any]) -> tuple[float, float, str]:
        return (
            -float(agg.get("success_rate", 0.0)),
            float(agg.get("mean_time_to_goal_s", math.inf)),
            str(agg["plugin_id"]),
        )

    return [agg["plugin_id"] for agg in sorted(plugin_aggregates, key=key)]


def write_leaderboard(source_dir: Path, output_dir: Path) -> tuple[int, list[Path]]:
    """Render leaderboard.md + leaderboard.html. Returns (row_count, sources)."""

    rows, sources = collect_baseline_rows(source_dir)
    if not rows:
        raise FileNotFoundError(f"no batch metrics.json files found under {source_dir}")

    output_dir.mkdir(parents=True, exist_ok=True)
    plugin_aggregates = aggregate_by_plugin(rows)
    cell_aggregates = aggregate_by_plugin_scenario(rows)
    plugin_order = _plugin_order(plugin_aggregates)
    scenarios = sorted({cell["scenario_id"] for cell in cell_aggregates})
    by_pair = {(cell["plugin_id"], cell["scenario_id"]): cell for cell in cell_aggregates}

    _write_markdown(output_dir / "leaderboard.md", source_dir, rows, plugin_aggregates, plugin_order, scenarios, by_pair, sources)
    _write_html(output_dir / "leaderboard.html", source_dir, rows, plugin_aggregates, plugin_order, scenarios, by_pair, sources)
    return len(rows), sources


def _write_markdown(
    out_path: Path,
    source_dir: Path,
    rows: list[dict[str, Any]],
    plugin_aggregates: list[dict[str, Any]],
    plugin_order: list[str],
    scenarios: list[str],
    by_pair: dict[tuple[str, str], dict[str, Any]],
    sources: list[Path],
) -> None:
    plugin_by_id = {agg["plugin_id"]: agg for agg in plugin_aggregates}

    lines = [
        "# Leaderboard",
        "",
        "Cross-baseline comparison generated from `metrics.json` batch artifacts.",
        f"Source: `{source_dir}` ({len(rows)} runs across {len(plugin_order)} plugins "
        f"and {len(scenarios)} scenarios).",
        "",
        "This is a metric vector view; the project deliberately does not assign a",
        "single scalar score. Plugins are ordered by success rate, then by mean",
        "time-to-goal as a tiebreaker.",
        "",
        "## Per-plugin aggregates",
        "",
        (
            "| Plugin | Runs | Success rate | Mean time (s) | "
            "Mean distance (m) | Mean final error (m) | Mean smoothness |"
        ),
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for plugin_id in plugin_order:
        agg = plugin_by_id[plugin_id]
        lines.append(
            f"| `{plugin_id}` | {agg['runs']} | "
            f"{agg['success_rate']:.2f} ({agg['successes']}/{agg['runs']}) | "
            f"{agg['mean_time_to_goal_s']:.3f} | "
            f"{agg['mean_distance_traveled_m']:.3f} | "
            f"{agg['mean_final_position_error_m']:.3f} | "
            f"{agg['mean_cmd_vel_smoothness']:.4f} |"
        )

    lines.extend(
        [
            "",
            "## Per-scenario success rate",
            "",
            "| Plugin \\ Scenario | " + " | ".join(f"`{s}`" for s in scenarios) + " |",
            "| --- | " + " | ".join(["---:"] * len(scenarios)) + " |",
        ]
    )
    for plugin_id in plugin_order:
        cells = []
        for scenario_id in scenarios:
            cell = by_pair.get((plugin_id, scenario_id))
            if cell is None:
                cells.append("—")
            else:
                cells.append(
                    f"{cell['success_rate']:.2f} ({cell['successes']}/{cell['runs']})"
                )
        lines.append(f"| `{plugin_id}` | " + " | ".join(cells) + " |")

    lines.extend(
        [
            "",
            "## Per-scenario mean time-to-goal (seconds)",
            "",
            "| Plugin \\ Scenario | " + " | ".join(f"`{s}`" for s in scenarios) + " |",
            "| --- | " + " | ".join(["---:"] * len(scenarios)) + " |",
        ]
    )
    for plugin_id in plugin_order:
        cells = []
        for scenario_id in scenarios:
            cell = by_pair.get((plugin_id, scenario_id))
            if cell is None:
                cells.append("—")
            else:
                cells.append(f"{cell['mean_time_to_goal_s']:.3f}")
        lines.append(f"| `{plugin_id}` | " + " | ".join(cells) + " |")

    lines.extend(
        [
            "",
            "## Per-scenario mean final position error (meters)",
            "",
            "| Plugin \\ Scenario | " + " | ".join(f"`{s}`" for s in scenarios) + " |",
            "| --- | " + " | ".join(["---:"] * len(scenarios)) + " |",
        ]
    )
    for plugin_id in plugin_order:
        cells = []
        for scenario_id in scenarios:
            cell = by_pair.get((plugin_id, scenario_id))
            if cell is None:
                cells.append("—")
            else:
                cells.append(f"{cell['mean_final_position_error_m']:.3f}")
        lines.append(f"| `{plugin_id}` | " + " | ".join(cells) + " |")

    lines.extend(
        [
            "",
            "## Sources",
            "",
        ]
    )
    for source in sources:
        lines.append(f"- `{source}`")
    lines.append("")
    lines.append("Generated by `nav2pg leaderboard`.")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_html(
    out_path: Path,
    source_dir: Path,
    rows: list[dict[str, Any]],
    plugin_aggregates: list[dict[str, Any]],
    plugin_order: list[str],
    scenarios: list[str],
    by_pair: dict[tuple[str, str], dict[str, Any]],
    sources: list[Path],
) -> None:
    plugin_by_id = {agg["plugin_id"]: agg for agg in plugin_aggregates}

    def th_scenarios() -> str:
        return "".join(f"<th>{html.escape(s)}</th>" for s in scenarios)

    def cell_text(cell: dict[str, Any] | None, formatter) -> str:
        return "&mdash;" if cell is None else formatter(cell)

    plugin_aggregate_rows = []
    for plugin_id in plugin_order:
        agg = plugin_by_id[plugin_id]
        plugin_aggregate_rows.append(
            "<tr>"
            f"<td><code>{html.escape(plugin_id)}</code></td>"
            f"<td>{agg['runs']}</td>"
            f"<td>{agg['success_rate']:.2f} ({agg['successes']}/{agg['runs']})</td>"
            f"<td>{agg['mean_time_to_goal_s']:.3f}</td>"
            f"<td>{agg['mean_distance_traveled_m']:.3f}</td>"
            f"<td>{agg['mean_final_position_error_m']:.3f}</td>"
            f"<td>{agg['mean_cmd_vel_smoothness']:.4f}</td>"
            "</tr>"
        )

    def matrix_rows(formatter) -> str:
        out = []
        for plugin_id in plugin_order:
            cells = [
                f"<td>{cell_text(by_pair.get((plugin_id, scenario_id)), formatter)}</td>"
                for scenario_id in scenarios
            ]
            out.append(f"<tr><td><code>{html.escape(plugin_id)}</code></td>{''.join(cells)}</tr>")
        return "".join(out)

    sources_list = "".join(f"<li><code>{html.escape(str(s))}</code></li>" for s in sources)

    html_text = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>nav2-playground leaderboard</title>
  <style>
    body {{ font-family: sans-serif; margin: 2rem; color: #202124; }}
    table {{ border-collapse: collapse; width: 100%; margin-bottom: 1.5rem; }}
    th, td {{ border: 1px solid #d0d7de; padding: 0.4rem 0.5rem; text-align: left; }}
    th {{ background: #f6f8fa; }}
    code {{ background: #f6f8fa; padding: 0.1rem 0.25rem; }}
    h1, h2 {{ color: #1f2328; }}
    .note {{ color: #57606a; font-size: 0.9rem; }}
  </style>
</head>
<body>
  <h1>nav2-playground leaderboard</h1>
  <p>Source: <code>{html.escape(str(source_dir))}</code>
    &mdash; {len(rows)} runs across {len(plugin_order)} plugins and {len(scenarios)} scenarios.</p>
  <p class="note">Metric vector view. The project does not assign a single scalar score.
    Plugins are ordered by success rate, then mean time-to-goal.</p>

  <h2>Per-plugin aggregates</h2>
  <table>
    <thead>
      <tr>
        <th>Plugin</th>
        <th>Runs</th>
        <th>Success rate</th>
        <th>Mean time (s)</th>
        <th>Mean distance (m)</th>
        <th>Mean final error (m)</th>
        <th>Mean smoothness</th>
      </tr>
    </thead>
    <tbody>{''.join(plugin_aggregate_rows)}</tbody>
  </table>

  <h2>Per-scenario success rate</h2>
  <table>
    <thead><tr><th>Plugin \\ Scenario</th>{th_scenarios()}</tr></thead>
    <tbody>{matrix_rows(lambda c: f"{c['success_rate']:.2f} ({c['successes']}/{c['runs']})")}</tbody>
  </table>

  <h2>Per-scenario mean time-to-goal (seconds)</h2>
  <table>
    <thead><tr><th>Plugin \\ Scenario</th>{th_scenarios()}</tr></thead>
    <tbody>{matrix_rows(lambda c: f"{c['mean_time_to_goal_s']:.3f}")}</tbody>
  </table>

  <h2>Per-scenario mean final position error (meters)</h2>
  <table>
    <thead><tr><th>Plugin \\ Scenario</th>{th_scenarios()}</tr></thead>
    <tbody>{matrix_rows(lambda c: f"{c['mean_final_position_error_m']:.3f}")}</tbody>
  </table>

  <h2>Sources</h2>
  <ul>{sources_list}</ul>
</body>
</html>
"""
    out_path.write_text(html_text, encoding="utf-8")


def _mean(values) -> float:
    items = [float(v) for v in values]
    return sum(items) / len(items) if items else 0.0
