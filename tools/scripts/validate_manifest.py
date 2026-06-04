#!/usr/bin/env python3
"""Validate nav2-playground metadata from a source checkout."""

from __future__ import annotations

from nav2_playground_eval.cli import main

if __name__ == "__main__":
    raise SystemExit(main(["validate"]))
