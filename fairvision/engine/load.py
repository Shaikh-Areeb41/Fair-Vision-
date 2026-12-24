"""Read a CSV as text and propose a setup. Nothing is decided for the user."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

PROTECTED_WORDS = ("gender", "sex", "age", "religion", "marital", "district", "urban", "صنف", "جنس", "عمر", "مذہب")
OUTCOME_WORDS = ("outcome", "decision", "approved", "status", "result", "label", "فیصلہ")


class LoadError(ValueError):
    pass


@dataclass(frozen=True)
class Loaded:
    frame: pd.DataFrame
    dropped_rows: int


@dataclass(frozen=True)
class Proposal:
    outcome_candidates: list[str]
    protected_candidates: list[str]


def fingerprint(frame: pd.DataFrame) -> str:
    text = frame.to_csv(index=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_csv(path: str | Path) -> Loaded:
    path = Path(path)
    if path.suffix.lower() != ".csv":
        # Pickle and joblib files can run code when opened, so only CSV is read.
        raise LoadError("Only CSV files can be loaded.")
    bad: list[list[str]] = []
    try:
        frame = pd.read_csv(
            path, dtype=str, keep_default_na=False, encoding="utf-8-sig",
            engine="python", on_bad_lines=lambda row: bad.append(row),
        )
    except pd.errors.EmptyDataError:
        raise LoadError("The file has no rows.") from None
    except UnicodeDecodeError:
        raise LoadError("The file is not UTF-8 text.") from None
    if frame.empty:
        raise LoadError("The file has no rows.")
    frame.columns = [str(c).strip() for c in frame.columns]
    return Loaded(frame, len(bad))


def propose(frame: pd.DataFrame) -> Proposal:
    def named(column: str, words: tuple[str, ...]) -> bool:
        parts = column.lower().replace("-", "_").replace(" ", "_").split("_")
        return any(word in parts for word in words)

    two_valued = [c for c in frame.columns if frame[c][frame[c] != ""].nunique() == 2]
    outcomes = sorted(two_valued, key=lambda c: not named(c, OUTCOME_WORDS))
    protected = [c for c in frame.columns if named(c, PROTECTED_WORDS)]
    return Proposal(outcomes, protected)
