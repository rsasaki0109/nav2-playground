#!/usr/bin/env python3
"""Compare two nav2-playground summary CSV files."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path


def load_rows(path: Path) -> dict[tuple[str, str, str], dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return {
            (row["plugin_id"], row["scenario_id"], row["seed"]): row
            for row in csv.DictReader(handle)
        }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("base", type=Path)
    parser.add_argument("head", type=Path)
    args = parser.parse_args()

    base = load_rows(args.base)
    head = load_rows(args.head)
    print("| Plugin | Scenario | Seed | Success | Time Delta (s) |")
    print("| --- | --- | ---: | --- | ---: |")
    for key, head_row in sorted(head.items()):
        base_row = base.get(key)
        if not base_row:
            continue
        delta = float(head_row["time_to_goal_s"]) - float(base_row["time_to_goal_s"])
        print(
            f"| `{key[0]}` | `{key[1]}` | {key[2]} | {head_row['success']} | {delta:.3f} |"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

