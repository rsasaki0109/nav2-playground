#!/usr/bin/env python3
"""Verify pluginlib discovery for nav2-playground in-tree plugins.

For each plugin in registry/plugins.yaml that ships its own plugin.xml
(``kind != baseline_stack``), check that:

* The plugin.xml file exists in the source tree.
* The declared plugin_class string appears as a registered class for the
  matching base_class via pluginlib.

The pluginlib check uses ``ros2 pluginlib classes`` when available, falling
back to scanning install share directories for plugin.xml entries. The
fallback keeps the script usable even when ros2 cli is not on PATH.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import xml.etree.ElementTree as ET
from collections.abc import Iterable
from pathlib import Path

import yaml


def find_repo_root(start: Path) -> Path:
    for candidate in [start, *start.parents]:
        if (candidate / "registry" / "plugins.yaml").exists():
            return candidate
    raise FileNotFoundError("registry/plugins.yaml not found above given path")


def load_plugins(root: Path) -> list[dict]:
    data = yaml.safe_load((root / "registry" / "plugins.yaml").read_text(encoding="utf-8"))
    return [p for p in data.get("plugins", []) if isinstance(p, dict)]


def manifest_path_for(plugin: dict, root: Path) -> Path | None:
    manifest = plugin.get("manifest")
    if not manifest:
        return None
    path = root / manifest
    return path if path.exists() else None


def plugin_xml_paths(plugin: dict, root: Path) -> list[Path]:
    manifest = manifest_path_for(plugin, root)
    if manifest is None:
        return []
    return list(manifest.parent.glob("plugin.xml"))


def install_share_xmls(root: Path, ros_package: str) -> list[Path]:
    share = root / "install" / ros_package / "share" / ros_package
    if not share.exists():
        return []
    return list(share.glob("*.xml"))


def extract_classes(xml_paths: Iterable[Path]) -> set[tuple[str, str]]:
    classes: set[tuple[str, str]] = set()
    for path in xml_paths:
        try:
            tree = ET.parse(path)
        except ET.ParseError:
            continue
        for class_elem in tree.iter("class"):
            type_attr = class_elem.attrib.get("type") or class_elem.attrib.get("name")
            base_attr = class_elem.attrib.get("base_class_type")
            if type_attr and base_attr:
                classes.add((base_attr, type_attr))
    return classes


def ros2_pluginlib_classes(base_class: str) -> set[str] | None:
    if shutil.which("ros2") is None:
        return None
    try:
        result = subprocess.run(
            ["ros2", "pluginlib", "classes", base_class],
            check=False,
            capture_output=True,
            text=True,
            timeout=15.0,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    classes = set()
    for line in result.stdout.splitlines():
        token = line.strip()
        if token:
            classes.add(token)
    return classes


def check_plugin(plugin: dict, root: Path) -> tuple[bool, list[str]]:
    plugin_id = plugin.get("id", "?")
    kind = plugin.get("kind", "")
    if kind == "baseline_stack":
        return True, [f"{plugin_id}: baseline stack (skipped)"]

    nav2 = plugin.get("nav2", {}) or {}
    plugin_class = nav2.get("plugin_class")
    base_class = nav2.get("base_class")
    if not plugin_class or not base_class:
        return False, [f"{plugin_id}: registry entry missing nav2.plugin_class or base_class"]

    messages: list[str] = []
    source_xmls = plugin_xml_paths(plugin, root)
    if not source_xmls:
        messages.append(f"{plugin_id}: plugin.xml not found in source tree")
        return False, messages
    source_classes = extract_classes(source_xmls)
    if (base_class, plugin_class) not in source_classes:
        messages.append(
            f"{plugin_id}: source plugin.xml does not export ({base_class}, {plugin_class})"
        )
        return False, messages

    ros_package = plugin.get("ros_package", "")
    install_classes = extract_classes(install_share_xmls(root, ros_package))
    install_found = (base_class, plugin_class) in install_classes

    runtime_classes = ros2_pluginlib_classes(base_class)
    runtime_found = runtime_classes is not None and plugin_class in runtime_classes

    if runtime_classes is not None:
        if runtime_found:
            messages.append(f"{plugin_id}: pluginlib registered (ros2 pluginlib)")
            return True, messages
        if install_found:
            messages.append(
                f"{plugin_id}: install/ exports class but ros2 pluginlib did not list it"
            )
            return False, messages
        messages.append(
            f"{plugin_id}: not registered with pluginlib; check colcon build and sourcing"
        )
        return False, messages

    if install_found:
        messages.append(f"{plugin_id}: install/ share/ exports class (ros2 cli unavailable)")
        return True, messages
    messages.append(
        f"{plugin_id}: install/ share/ does not export class; run colcon build before checking"
    )
    return False, messages


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo-root",
        default=str(Path.cwd()),
        help="Repository root containing registry/plugins.yaml",
    )
    args = parser.parse_args(argv)
    root = find_repo_root(Path(args.repo_root).resolve())

    plugins = load_plugins(root)
    failures = 0
    for plugin in plugins:
        ok, messages = check_plugin(plugin, root)
        for line in messages:
            print(line)
        if not ok:
            failures += 1
    if failures:
        print(f"\n{failures} plugin(s) failed discovery validation")
        return 1
    print("\nAll plugin discovery checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
