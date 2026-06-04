"""Baseline-vs-candidate diff renderer.

Reads two ``metrics.json`` trees (baseline + candidate) and emits a
delta view per (plugin, scenario) pair, plus per-plugin aggregates.
Designed for PR review: a contributor runs the candidate sweep, points
``nav2pg diff`` at it, and reviewers can see how a change moved the
metric vector against the baseline snapshot.

The output does *not* impose pass/fail. PR gates remain `success`,
`timeout`, schema validity, and `require_success_for` plugins per
`adding_a_benchmark.md`; this diff is informational.
"""

from __future__ import annotations

import html
import json
import math
from collections import OrderedDict
from pathlib import Path
from typing import Any

from nav2_playground_eval.reports.leaderboard import (
    aggregate_by_plugin_scenario,
    collect_baseline_rows,
)

# Metrics where a larger value is worse (so delta > 0 is regression).
_METRIC_DIRECTIONS = {
    "success_rate": "higher_is_better",
    "mean_time_to_goal_s": "lower_is_better",
    "mean_distance_traveled_m": "lower_is_better",
    "mean_final_position_error_m": "lower_is_better",
    "mean_cmd_vel_smoothness": "lower_is_better",
}


def compute_diff_cells(
    baseline_cells: list[dict[str, Any]],
    candidate_cells: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Return (paired_diffs, only_in_baseline, only_in_candidate)."""

    def index(cells):
        return {(c["plugin_id"], c["scenario_id"]): c for c in cells}

    base_index = index(baseline_cells)
    cand_index = index(candidate_cells)

    paired: list[dict[str, Any]] = []
    for key in sorted(set(base_index) & set(cand_index)):
        base = base_index[key]
        cand = cand_index[key]
        deltas: dict[str, float] = {}
        regression_flags: dict[str, bool] = {}
        for metric, direction in _METRIC_DIRECTIONS.items():
            base_val = float(base.get(metric, 0.0))
            cand_val = float(cand.get(metric, 0.0))
            delta = round(cand_val - base_val, 4)
            deltas[metric] = delta
            if math.isclose(delta, 0.0, abs_tol=1e-9):
                regression_flags[metric] = False
            elif direction == "higher_is_better":
                regression_flags[metric] = delta < 0
            else:
                regression_flags[metric] = delta > 0
        paired.append(
            {
                "plugin_id": key[0],
                "scenario_id": key[1],
                "baseline": base,
                "candidate": cand,
                "deltas": deltas,
                "regressions": regression_flags,
                "any_regression": any(regression_flags.values()),
            }
        )

    only_baseline = [base_index[key] for key in sorted(set(base_index) - set(cand_index))]
    only_candidate = [cand_index[key] for key in sorted(set(cand_index) - set(base_index))]
    return paired, only_baseline, only_candidate


def write_diff(baseline_dir: Path, candidate_dir: Path, output_dir: Path) -> dict[str, Any]:
    baseline_rows, baseline_sources = collect_baseline_rows(baseline_dir)
    candidate_rows, candidate_sources = collect_baseline_rows(candidate_dir)
    if not baseline_rows:
        raise FileNotFoundError(f"no batch metrics.json files found under {baseline_dir}")
    if not candidate_rows:
        raise FileNotFoundError(f"no batch metrics.json files found under {candidate_dir}")

    baseline_cells = aggregate_by_plugin_scenario(baseline_rows)
    candidate_cells = aggregate_by_plugin_scenario(candidate_rows)
    paired, only_baseline, only_candidate = compute_diff_cells(baseline_cells, candidate_cells)

    output_dir.mkdir(parents=True, exist_ok=True)
    summary = {
        "baseline_dir": str(baseline_dir),
        "candidate_dir": str(candidate_dir),
        "baseline_batches": len(baseline_sources),
        "candidate_batches": len(candidate_sources),
        "paired_pairs": len(paired),
        "only_in_baseline": len(only_baseline),
        "only_in_candidate": len(only_candidate),
        "regressed_pairs": sum(1 for p in paired if p["any_regression"]),
    }
    _write_markdown(output_dir / "diff.md", summary, paired, only_baseline, only_candidate)
    _write_html(output_dir / "diff.html", summary, paired, only_baseline, only_candidate)
    return summary


def _fmt_delta(value: float, regression: bool, fmt: str = "{:+.3f}") -> str:
    if math.isclose(value, 0.0, abs_tol=1e-9):
        return "0"
    marker = " ⚠" if regression else ""
    return fmt.format(value) + marker


def _write_markdown(
    out_path: Path,
    summary: dict[str, Any],
    paired: list[dict[str, Any]],
    only_baseline: list[dict[str, Any]],
    only_candidate: list[dict[str, Any]],
) -> None:
    lines = [
        "# Baseline vs Candidate Diff",
        "",
        f"Baseline: `{summary['baseline_dir']}` ({summary['baseline_batches']} batches)",
        f"Candidate: `{summary['candidate_dir']}` ({summary['candidate_batches']} batches)",
        "",
        f"Paired (plugin × scenario) pairs: {summary['paired_pairs']}",
        f"Regressed pairs (any metric worse): {summary['regressed_pairs']}",
        f"Only in baseline: {summary['only_in_baseline']}",
        f"Only in candidate: {summary['only_in_candidate']}",
        "",
        "Regression markers (⚠) flag a metric that moved against its preferred",
        "direction. The diff is informational; PR gates remain `success`,",
        "`timeout`, schema validity, and `require_success_for` plugins.",
        "",
        "## Pair deltas",
        "",
        (
            "| Plugin | Scenario | Δ success rate | Δ mean time (s) | "
            "Δ mean distance (m) | Δ mean final err (m) | Δ smoothness |"
        ),
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    sorted_paired = sorted(
        paired,
        key=lambda p: (
            -int(p["any_regression"]),
            p["plugin_id"],
            p["scenario_id"],
        ),
    )
    for pair in sorted_paired:
        d = pair["deltas"]
        r = pair["regressions"]
        lines.append(
            f"| `{pair['plugin_id']}` | `{pair['scenario_id']}` | "
            f"{_fmt_delta(d['success_rate'], r['success_rate'], '{:+.2f}')} | "
            f"{_fmt_delta(d['mean_time_to_goal_s'], r['mean_time_to_goal_s'])} | "
            f"{_fmt_delta(d['mean_distance_traveled_m'], r['mean_distance_traveled_m'])} | "
            f"{_fmt_delta(d['mean_final_position_error_m'], r['mean_final_position_error_m'])} | "
            f"{_fmt_delta(d['mean_cmd_vel_smoothness'], r['mean_cmd_vel_smoothness'], '{:+.4f}')} |"
        )

    if only_baseline:
        lines.extend(
            [
                "",
                "## Pairs only in baseline (candidate did not produce these)",
                "",
                "| Plugin | Scenario | Baseline runs |",
                "| --- | --- | ---: |",
            ]
        )
        for cell in only_baseline:
            lines.append(
                f"| `{cell['plugin_id']}` | `{cell['scenario_id']}` | {cell['runs']} |"
            )

    if only_candidate:
        lines.extend(
            [
                "",
                "## Pairs only in candidate (new coverage)",
                "",
                "| Plugin | Scenario | Candidate runs |",
                "| --- | --- | ---: |",
            ]
        )
        for cell in only_candidate:
            lines.append(
                f"| `{cell['plugin_id']}` | `{cell['scenario_id']}` | {cell['runs']} |"
            )

    lines.append("")
    lines.append("Generated by `nav2pg diff`.")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_html(
    out_path: Path,
    summary: dict[str, Any],
    paired: list[dict[str, Any]],
    only_baseline: list[dict[str, Any]],
    only_candidate: list[dict[str, Any]],
) -> None:
    sorted_paired = sorted(
        paired,
        key=lambda p: (
            -int(p["any_regression"]),
            p["plugin_id"],
            p["scenario_id"],
        ),
    )

    def cell(delta: float, regression: bool, fmt: str = "{:+.3f}") -> str:
        if math.isclose(delta, 0.0, abs_tol=1e-9):
            return "<td>0</td>"
        css_class = "regression" if regression else "ok"
        marker = " &#9888;" if regression else ""
        return f'<td class="{css_class}">{fmt.format(delta)}{marker}</td>'

    pair_rows = []
    for pair in sorted_paired:
        d = pair["deltas"]
        r = pair["regressions"]
        pair_rows.append(
            "<tr>"
            f"<td><code>{html.escape(pair['plugin_id'])}</code></td>"
            f"<td><code>{html.escape(pair['scenario_id'])}</code></td>"
            f"{cell(d['success_rate'], r['success_rate'], '{:+.2f}')}"
            f"{cell(d['mean_time_to_goal_s'], r['mean_time_to_goal_s'])}"
            f"{cell(d['mean_distance_traveled_m'], r['mean_distance_traveled_m'])}"
            f"{cell(d['mean_final_position_error_m'], r['mean_final_position_error_m'])}"
            f"{cell(d['mean_cmd_vel_smoothness'], r['mean_cmd_vel_smoothness'], '{:+.4f}')}"
            "</tr>"
        )

    only_baseline_rows = "".join(
        f"<tr><td><code>{html.escape(c['plugin_id'])}</code></td>"
        f"<td><code>{html.escape(c['scenario_id'])}</code></td>"
        f"<td>{c['runs']}</td></tr>"
        for c in only_baseline
    )
    only_candidate_rows = "".join(
        f"<tr><td><code>{html.escape(c['plugin_id'])}</code></td>"
        f"<td><code>{html.escape(c['scenario_id'])}</code></td>"
        f"<td>{c['runs']}</td></tr>"
        for c in only_candidate
    )

    only_baseline_section = (
        ""
        if not only_baseline
        else f"""
  <h2>Pairs only in baseline</h2>
  <table>
    <thead><tr><th>Plugin</th><th>Scenario</th><th>Baseline runs</th></tr></thead>
    <tbody>{only_baseline_rows}</tbody>
  </table>"""
    )
    only_candidate_section = (
        ""
        if not only_candidate
        else f"""
  <h2>Pairs only in candidate</h2>
  <table>
    <thead><tr><th>Plugin</th><th>Scenario</th><th>Candidate runs</th></tr></thead>
    <tbody>{only_candidate_rows}</tbody>
  </table>"""
    )

    html_text = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>nav2-playground diff</title>
  <style>
    body {{ font-family: sans-serif; margin: 2rem; color: #202124; }}
    table {{ border-collapse: collapse; width: 100%; margin-bottom: 1.5rem; }}
    th, td {{ border: 1px solid #d0d7de; padding: 0.4rem 0.5rem; text-align: left; }}
    th {{ background: #f6f8fa; }}
    code {{ background: #f6f8fa; padding: 0.1rem 0.25rem; }}
    td.regression {{ background: #ffe3e3; color: #6f1f1f; }}
    td.ok {{ background: #e6f4ea; color: #1f6f37; }}
    .note {{ color: #57606a; font-size: 0.9rem; }}
    h1, h2 {{ color: #1f2328; }}
  </style>
</head>
<body>
  <h1>nav2-playground diff</h1>
  <p>Baseline: <code>{html.escape(summary['baseline_dir'])}</code> ({summary['baseline_batches']} batches)</p>
  <p>Candidate: <code>{html.escape(summary['candidate_dir'])}</code> ({summary['candidate_batches']} batches)</p>
  <p>Paired pairs: {summary['paired_pairs']} &middot; Regressed: {summary['regressed_pairs']}
    &middot; Only baseline: {summary['only_in_baseline']}
    &middot; Only candidate: {summary['only_in_candidate']}</p>
  <p class="note">Regression highlight flags metrics that moved against their preferred direction.
    Diff is informational; PR gates stay on schema validity and `require_success_for`.</p>

  <h2>Pair deltas</h2>
  <table>
    <thead>
      <tr>
        <th>Plugin</th>
        <th>Scenario</th>
        <th>&Delta; success rate</th>
        <th>&Delta; mean time (s)</th>
        <th>&Delta; mean distance (m)</th>
        <th>&Delta; mean final err (m)</th>
        <th>&Delta; smoothness</th>
      </tr>
    </thead>
    <tbody>{''.join(pair_rows)}</tbody>
  </table>{only_baseline_section}{only_candidate_section}
</body>
</html>
"""
    out_path.write_text(html_text, encoding="utf-8")
