"""HTML report generation."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any


def _run_artifact_paths(results_dir: Path, run: dict[str, Any]) -> dict[str, Path]:
    """Return relative paths to per-run PNGs that exist on disk."""

    plugin_id = run.get("plugin_id", "")
    scenario_id = str(run.get("scenario_id", "")).replace("/", "_")
    seed = run.get("seed", 0)
    candidates = [
        results_dir / "runs" / f"{plugin_id}__{scenario_id}__seed{seed}",
        results_dir,  # single-run case
    ]
    found: dict[str, Path] = {}
    for base in candidates:
        for name in ("trajectory.png", "cmd_vel.png"):
            png = base / name
            if png.exists():
                key = name.rsplit(".", 1)[0]
                if key not in found:
                    try:
                        found[key] = png.relative_to(results_dir)
                    except ValueError:
                        found[key] = png
    return found


from nav2_playground_eval.reports.aggregate import (
    aggregate_by_plugin,
    execution_mode,
    flatten_results,
)


def write_html_report(results_dir: Path) -> None:
    metrics_path = results_dir / "metrics.json"
    data = json.loads(metrics_path.read_text(encoding="utf-8"))
    rows = flatten_results(data)
    mode = execution_mode(data, rows)
    aggregates = aggregate_by_plugin(rows)

    aggregate_rows = []
    for agg in aggregates:
        aggregate_rows.append(
            "<tr>"
            f"<td><code>{html.escape(agg['plugin_id'])}</code></td>"
            f"<td>{agg['runs']}</td>"
            f"<td>{agg['success_rate']:.2f} ({agg['successes']}/{agg['runs']})</td>"
            f"<td>{agg['mean_time_to_goal_s']:.3f}</td>"
            f"<td>{agg['mean_distance_traveled_m']:.3f}</td>"
            f"<td>{agg['mean_final_position_error_m']:.3f}</td>"
            f"<td>{agg['mean_cmd_vel_smoothness']:.3f}</td>"
            "</tr>"
        )

    body_rows = []
    viz_sections: list[str] = []
    for result in rows:
        run = result["run"]
        outcome = result["outcome"]
        metrics = result["metrics"]
        error_code = outcome.get("error_code") or ""
        body_rows.append(
            "<tr>"
            f"<td><code>{html.escape(run['plugin_id'])}</code></td>"
            f"<td><code>{html.escape(run['scenario_id'])}</code></td>"
            f"<td>{run['seed']}</td>"
            f"<td>{outcome['success']}</td>"
            f"<td>{metrics['time_to_goal_s']}</td>"
            f"<td>{metrics['distance_traveled_m']}</td>"
            f"<td>{metrics['final_position_error_m']}</td>"
            f"<td>{metrics['cmd_vel_smoothness']}</td>"
            f"<td><code>{html.escape(str(error_code))}</code></td>"
            "</tr>"
        )
        artifact_paths = _run_artifact_paths(results_dir, run)
        if artifact_paths:
            label = (
                f"{run['plugin_id']} / {run['scenario_id']} / seed {run['seed']}"
            )
            imgs = []
            for kind in ("trajectory", "cmd_vel"):
                if kind in artifact_paths:
                    src = html.escape(str(artifact_paths[kind]).replace("\\", "/"))
                    imgs.append(
                        f'<figure><img src="{src}" alt="{kind}" loading="lazy">'
                        f'<figcaption>{html.escape(kind)}</figcaption></figure>'
                    )
            if imgs:
                viz_sections.append(
                    f'<section class="viz"><h3>{html.escape(label)}</h3>'
                    f'<div class="figs">{"".join(imgs)}</div></section>'
                )
    viz_block = (
        ""
        if not viz_sections
        else (
            "<h2>Visualisations</h2>"
            '<p class="note">Per-run trajectory and cmd_vel renders from '
            "<code>nav2pg viz</code>. Regenerate with <code>make viz "
            f"VIZ_TARGET={results_dir}</code>.</p>"
            + "".join(viz_sections)
        )
    )

    html_text = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>nav2-playground report</title>
  <style>
    body {{ font-family: sans-serif; margin: 2rem; color: #202124; }}
    table {{ border-collapse: collapse; width: 100%; margin-bottom: 1.5rem; }}
    th, td {{ border: 1px solid #d0d7de; padding: 0.4rem 0.5rem; text-align: left; }}
    th {{ background: #f6f8fa; }}
    code {{ background: #f6f8fa; padding: 0.1rem 0.25rem; }}
    h1, h2, h3 {{ color: #1f2328; }}
    section.viz {{ margin-bottom: 1.5rem; }}
    section.viz .figs {{ display: flex; flex-wrap: wrap; gap: 1rem; }}
    section.viz figure {{ margin: 0; max-width: 480px; }}
    section.viz img {{ max-width: 100%; height: auto; border: 1px solid #d0d7de; }}
    section.viz figcaption {{ font-size: 0.85rem; color: #57606a; }}
    p.note {{ color: #57606a; font-size: 0.9rem; }}
  </style>
</head>
<body>
  <h1>nav2-playground report</h1>
  <p>Source artifact: <code>metrics.json</code></p>
  <p>Execution mode: <code>{html.escape(mode)}</code></p>
  <p>Total runs: {len(rows)}</p>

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
    <tbody>
      {''.join(aggregate_rows)}
    </tbody>
  </table>

  <h2>Individual runs</h2>
  <table>
    <thead>
      <tr>
        <th>Plugin</th>
        <th>Scenario</th>
        <th>Seed</th>
        <th>Success</th>
        <th>Time to goal (s)</th>
        <th>Distance (m)</th>
        <th>Final error (m)</th>
        <th>Smoothness</th>
        <th>Error code</th>
      </tr>
    </thead>
    <tbody>
      {''.join(body_rows)}
    </tbody>
  </table>

  {viz_block}
</body>
</html>
"""
    (results_dir / "report.html").write_text(html_text, encoding="utf-8")
