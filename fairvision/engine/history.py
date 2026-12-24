"""Results are only ever put side by side when they come from the same data."""
from __future__ import annotations


def related(results: list) -> list[list]:
    groups: dict = {}
    for result in results:
        groups.setdefault((result.fingerprint, repr(result.setup)), []).append(result)
    return list(groups.values())
