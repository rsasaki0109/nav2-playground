"""Command-line interface for nav2-playground experiments."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path
from typing import Any

import yaml

from nav2_playground_eval.reports.diff import write_diff
from nav2_playground_eval.reports.html_report import write_html_report
from nav2_playground_eval.reports.leaderboard import write_leaderboard
from nav2_playground_eval.reports.markdown_report import write_run_markdown
from nav2_playground_eval.runner import Runner, write_batch_artifacts


def find_repo_root(start: Path | None = None) -> Path:
    """Find the repo root by walking upward from the current directory."""
    current = (start or Path.cwd()).resolve()
    for candidate in [current, *current.parents]:
        if (candidate / "registry" / "plugins.yaml").exists():
            return candidate
    raise FileNotFoundError("Could not find repo root containing registry/plugins.yaml")


def load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a YAML mapping")
    return data


def load_registry(root: Path, name: str) -> dict[str, Any]:
    return load_yaml(root / "registry" / f"{name}.yaml")


def registry_items(root: Path, name: str, key: str) -> list[dict[str, Any]]:
    data = load_registry(root, name)
    items = data.get(key, [])
    if not isinstance(items, list):
        raise ValueError(f"registry/{name}.yaml field {key} must be a list")
    return items


def item_by_id(items: list[dict[str, Any]], item_id: str) -> dict[str, Any]:
    for item in items:
        if item.get("id") == item_id:
            return item
    raise KeyError(item_id)


def scenario_path(root: Path, scenario_id: str) -> Path:
    item = item_by_id(registry_items(root, "scenarios", "scenarios"), scenario_id)
    return root / item["path"]


def benchmark_path(root: Path, benchmark_id: str) -> Path:
    item = item_by_id(registry_items(root, "benchmarks", "benchmarks"), benchmark_id)
    return root / item["path"]


def prepare_output_dir(output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    for filename in ["metrics.json", "summary.csv", "report.html", "report.md", "run.md"]:
        path = output_dir / filename
        if path.exists():
            path.unlink()
    runs_dir = output_dir / "runs"
    if runs_dir.exists():
        shutil.rmtree(runs_dir)


def print_items(root: Path, collection: str) -> int:
    if collection == "plugins":
        for item in registry_items(root, "plugins", "plugins"):
            print(f"{item['id']}\t{item.get('kind', '')}\t{item.get('status', '')}")
    elif collection == "scenarios":
        for item in registry_items(root, "scenarios", "scenarios"):
            print(f"{item['id']}\t{item.get('backend', '')}\t{item.get('path', '')}")
    elif collection == "benchmarks":
        for item in registry_items(root, "benchmarks", "benchmarks"):
            print(f"{item['id']}\t{item.get('ci_role', '')}\t{item.get('path', '')}")
    else:
        raise ValueError(f"Unknown list collection: {collection}")
    return 0


def _validate_scenario_fields(scenario_id: str, path: Path, data: dict[str, Any]) -> list[str]:
    """Check required runtime fields so make validate catches launch-time gaps."""
    errors: list[str] = []
    location = f"scenario {scenario_id} ({path})"

    sim = data.get("sim")
    if not isinstance(sim, dict):
        errors.append(f"{location} missing sim block")
    else:
        for field in ("backend", "launch_package", "launch_file"):
            if not sim.get(field):
                errors.append(f"{location} missing sim.{field}")

    map_info = data.get("map")
    if not isinstance(map_info, dict):
        errors.append(f"{location} missing map block")
    else:
        for field in ("package", "path"):
            if not map_info.get(field):
                errors.append(f"{location} missing map.{field}")

    task = data.get("task")
    if not isinstance(task, dict):
        errors.append(f"{location} missing task block")
        return errors

    if not task.get("type"):
        errors.append(f"{location} missing task.type")

    start = task.get("start")
    if not isinstance(start, dict):
        errors.append(f"{location} missing task.start")
    else:
        for axis in ("x", "y", "yaw"):
            if axis not in start:
                errors.append(f"{location} missing task.start.{axis}")

    goals = task.get("goals")
    if not isinstance(goals, list) or not goals:
        errors.append(f"{location} missing task.goals (non-empty list)")
    else:
        for index, goal in enumerate(goals):
            if not isinstance(goal, dict):
                errors.append(f"{location} task.goals[{index}] must be a mapping")
                continue
            for axis in ("x", "y", "yaw"):
                if axis not in goal:
                    errors.append(f"{location} task.goals[{index}] missing {axis}")

    return errors


def validate(root: Path) -> int:
    errors: list[str] = []

    plugin_ids = set()
    for plugin in registry_items(root, "plugins", "plugins"):
        plugin_id = plugin.get("id")
        if not plugin_id:
            errors.append("registry/plugins.yaml has a plugin without id")
            continue
        if plugin_id in plugin_ids:
            errors.append(f"duplicate plugin id: {plugin_id}")
        plugin_ids.add(plugin_id)
        manifest = plugin.get("manifest")
        if manifest and not (root / manifest).exists():
            errors.append(f"plugin {plugin_id} manifest missing: {manifest}")
        overlay = plugin.get("nav2", {}).get("params_overlay")
        if overlay:
            overlay_path = (
                root / Path(manifest).parent / overlay
                if manifest
                else root / overlay
            )
            if not overlay_path.exists() and not (root / overlay).exists():
                errors.append(f"plugin {plugin_id} params overlay missing: {overlay}")

    scenario_ids = set()
    for scenario in registry_items(root, "scenarios", "scenarios"):
        scenario_id = scenario.get("id")
        path = root / scenario.get("path", "")
        if not scenario_id:
            errors.append("registry/scenarios.yaml has a scenario without id")
            continue
        scenario_ids.add(scenario_id)
        if not path.exists():
            errors.append(f"scenario missing: {scenario_id} -> {path}")
            continue
        data = load_yaml(path)
        if data.get("id") != scenario_id:
            errors.append(f"scenario id mismatch in {path}: {data.get('id')} != {scenario_id}")
        errors.extend(_validate_scenario_fields(scenario_id, path, data))

    for benchmark in registry_items(root, "benchmarks", "benchmarks"):
        benchmark_id = benchmark.get("id")
        path = root / benchmark.get("path", "")
        if not benchmark_id:
            errors.append("registry/benchmarks.yaml has a benchmark without id")
            continue
        if not path.exists():
            errors.append(f"benchmark missing: {benchmark_id} -> {path}")
            continue
        data = load_yaml(path)
        for plugin_id in data.get("plugins", {}).get("include", []):
            if plugin_id not in plugin_ids:
                errors.append(f"benchmark {benchmark_id} references unknown plugin {plugin_id}")
        for scenario_id in data.get("scenarios", {}).get("include", []):
            if scenario_id not in scenario_ids:
                errors.append(f"benchmark {benchmark_id} references unknown scenario {scenario_id}")

    for manifest_path in root.glob("src/plugins/**/manifest.yaml"):
        data = load_yaml(manifest_path)
        for field in ["schema_version", "id", "kind", "status", "ros_package", "nav2"]:
            if field not in data:
                errors.append(f"{manifest_path} missing required field {field}")
        readme = manifest_path.parent / "README.md"
        config = manifest_path.parent / "config" / "default.yaml"
        if not readme.exists():
            errors.append(f"{manifest_path.parent} missing README.md")
        if not config.exists():
            errors.append(f"{manifest_path.parent} missing config/default.yaml")

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1

    print("Validation passed")
    return 0


def run_one(args: argparse.Namespace, root: Path) -> int:
    runner = Runner(root=root, execution_mode=args.execution_mode)
    scenario = load_yaml(scenario_path(root, args.scenario))
    prepare_output_dir(Path(args.output_dir))
    result = runner.run(
        plugin_id=args.plugin,
        scenario=scenario,
        benchmark_id=args.benchmark,
        seed=args.seed,
        output_dir=Path(args.output_dir),
    )
    write_batch_artifacts(Path(args.output_dir), [result], args.benchmark, args.execution_mode)
    return 0


def run_benchmark(args: argparse.Namespace, root: Path) -> int:
    benchmark = load_yaml(benchmark_path(root, args.benchmark))
    plugin_ids = [args.plugin] if args.plugin else benchmark.get("plugins", {}).get("include", [])
    scenario_ids = benchmark.get("scenarios", {}).get("include", [])
    seeds = benchmark.get("seeds", [0])
    prepare_output_dir(Path(args.output_dir))

    runner = Runner(root=root, execution_mode=args.execution_mode)
    results = []
    for plugin_id in plugin_ids:
        for scenario_id in scenario_ids:
            scenario = load_yaml(scenario_path(root, scenario_id))
            for seed in seeds:
                run_dir = Path(args.output_dir) / "runs" / (
                    f"{plugin_id}__{scenario_id.replace('/', '_')}__seed{seed}"
                )
                results.append(
                    runner.run(
                        plugin_id=plugin_id,
                        scenario=scenario,
                        benchmark_id=args.benchmark,
                        seed=int(seed),
                        output_dir=run_dir,
                    )
                )

    write_batch_artifacts(Path(args.output_dir), results, args.benchmark, args.execution_mode)
    return 0


def report(args: argparse.Namespace) -> int:
    results_dir = Path(args.results_dir)
    metrics_path = results_dir / "metrics.json"
    if not metrics_path.exists():
        raise FileNotFoundError(metrics_path)
    write_html_report(results_dir)
    write_run_markdown(results_dir)
    print(f"Wrote report artifacts in {results_dir}")
    return 0


def leaderboard(args: argparse.Namespace) -> int:
    source_dir = Path(args.source_dir)
    output_dir = Path(args.output_dir)
    if not source_dir.exists():
        raise FileNotFoundError(source_dir)
    row_count, sources = write_leaderboard(source_dir, output_dir)
    print(
        f"Wrote leaderboard.md and leaderboard.html to {output_dir} "
        f"({row_count} runs from {len(sources)} batches under {source_dir})"
    )
    return 0


def diff(args: argparse.Namespace) -> int:
    baseline_dir = Path(args.baseline_dir)
    candidate_dir = Path(args.candidate_dir)
    output_dir = Path(args.output_dir)
    if not baseline_dir.exists():
        raise FileNotFoundError(baseline_dir)
    if not candidate_dir.exists():
        raise FileNotFoundError(candidate_dir)
    summary = write_diff(baseline_dir, candidate_dir, output_dir)
    print(
        f"Wrote diff.md and diff.html to {output_dir} "
        f"(paired={summary['paired_pairs']}, regressed={summary['regressed_pairs']}, "
        f"only_baseline={summary['only_in_baseline']}, "
        f"only_candidate={summary['only_in_candidate']})"
    )
    return 0


def viz(args: argparse.Namespace) -> int:
    target = Path(args.target)
    if not target.exists():
        raise FileNotFoundError(target)
    candidates = sorted(target.glob("**/trajectory.csv"))
    if not candidates and (target / "trajectory.csv").exists():
        candidates = [target / "trajectory.csv"]
    if not candidates:
        print(f"WARN: no trajectory.csv found under {target}", file=sys.stderr)
        return 0

    try:
        from nav2_playground_viz.render_trajectory import (
            MatplotlibUnavailableError,
            TrajectoryMissingError,
            render_trajectory,
        )
        from nav2_playground_viz.render_velocity import (
            CmdVelMissingError,
            render_velocity,
        )
    except ImportError as exc:
        print(f"ERROR: nav2_playground_viz import failed: {exc}", file=sys.stderr)
        return 1

    written: list[Path] = []
    skipped: list[str] = []
    for traj_csv in candidates:
        run_dir = traj_csv.parent
        try:
            written.append(render_trajectory(run_dir))
        except (TrajectoryMissingError,) as exc:
            skipped.append(f"trajectory {run_dir}: {exc}")
        except MatplotlibUnavailableError as exc:
            print(f"WARN: matplotlib not available; skipping all viz: {exc}", file=sys.stderr)
            return 0
        try:
            written.append(render_velocity(run_dir))
        except CmdVelMissingError as exc:
            skipped.append(f"cmd_vel {run_dir}: {exc}")
        except MatplotlibUnavailableError as exc:
            print(f"WARN: matplotlib not available; skipping all viz: {exc}", file=sys.stderr)
            return 0

    print(f"Wrote {len(written)} PNG(s) under {target} ({len(skipped)} skipped)")
    for line in skipped:
        print(f"  skipped: {line}", file=sys.stderr)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nav2pg")
    parser.add_argument("--repo-root", default=None, help="Override repository root.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    list_parser = subparsers.add_parser("list")
    list_parser.add_argument("collection", choices=["plugins", "scenarios", "benchmarks"])

    subparsers.add_parser("validate")

    run_parser = subparsers.add_parser("run")
    run_parser.add_argument("--plugin", required=True)
    run_parser.add_argument("--scenario", required=True)
    run_parser.add_argument("--benchmark", default="ad_hoc")
    run_parser.add_argument("--seed", type=int, default=0)
    run_parser.add_argument("--output-dir", default="results/latest")
    run_parser.add_argument("--execution-mode", choices=["metadata", "ros"], default="metadata")

    bench_parser = subparsers.add_parser("bench")
    bench_parser.add_argument("--benchmark", required=True)
    bench_parser.add_argument("--plugin", default=None)
    bench_parser.add_argument("--output-dir", default="results/latest")
    bench_parser.add_argument("--execution-mode", choices=["metadata", "ros"], default="metadata")

    report_parser = subparsers.add_parser("report")
    report_parser.add_argument("results_dir", nargs="?", default="results/latest")

    leaderboard_parser = subparsers.add_parser(
        "leaderboard",
        help="Aggregate baseline metrics.json files into a cross-plugin comparison.",
    )
    leaderboard_parser.add_argument(
        "--source-dir",
        default="results/baselines",
        help="Directory tree containing per-baseline metrics.json files.",
    )
    leaderboard_parser.add_argument(
        "--output-dir",
        default="results/leaderboard",
        help="Directory where leaderboard.md and leaderboard.html are written.",
    )

    diff_parser = subparsers.add_parser(
        "diff",
        help="Compare a candidate results tree against a baseline tree.",
    )
    diff_parser.add_argument(
        "--baseline-dir",
        default="results/baselines",
        help="Baseline directory tree with batch metrics.json files.",
    )
    diff_parser.add_argument(
        "--candidate-dir",
        required=True,
        help="Candidate directory tree with batch metrics.json files (e.g. PR sweep).",
    )
    diff_parser.add_argument(
        "--output-dir",
        default="results/diff",
        help="Directory where diff.md and diff.html are written.",
    )

    viz_parser = subparsers.add_parser(
        "viz",
        help="Render trajectory.png and cmd_vel.png from per-run CSVs.",
    )
    viz_parser.add_argument(
        "target",
        nargs="?",
        default="results/latest",
        help="Run dir or results tree (walked for trajectory.csv files).",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(args.repo_root).resolve() if args.repo_root else find_repo_root()

    if args.command == "list":
        return print_items(root, args.collection)
    if args.command == "validate":
        return validate(root)
    if args.command == "run":
        return run_one(args, root)
    if args.command == "bench":
        return run_benchmark(args, root)
    if args.command == "report":
        return report(args)
    if args.command == "leaderboard":
        return leaderboard(args)
    if args.command == "diff":
        return diff(args)
    if args.command == "viz":
        return viz(args)
    raise ValueError(args.command)


if __name__ == "__main__":
    raise SystemExit(main())
