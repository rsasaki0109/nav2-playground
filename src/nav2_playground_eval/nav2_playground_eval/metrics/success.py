"""Success metric helpers."""

from __future__ import annotations


def navigation_success(timeout: bool, error_code: str | None) -> bool:
    return not timeout and error_code is None

