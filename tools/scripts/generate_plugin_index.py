#!/usr/bin/env python3
"""Print a Markdown plugin index from registry/plugins.yaml."""

from __future__ import annotations

from pathlib import Path

import yaml


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    data = yaml.safe_load((root / "registry" / "plugins.yaml").read_text(encoding="utf-8"))
    print("# Plugin Registry")
    print()
    print("| ID | Kind | Status | Package |")
    print("| --- | --- | --- | --- |")
    for plugin in data["plugins"]:
        print(
            f"| `{plugin['id']}` | {plugin.get('kind', '')} | "
            f"{plugin.get('status', '')} | `{plugin.get('ros_package', '')}` |"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

