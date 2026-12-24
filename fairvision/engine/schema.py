"""The user's confirmed setup, applied the same way everywhere."""
from __future__ import annotations

import difflib
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from fairvision.engine.load import fingerprint

MISSING = {"", "?", "na", "n/a", "none", "null", "nan", "inf", "-inf", "infinity", "-infinity"}


class SchemaError(ValueError):
    pass


def _clean(column: pd.Series) -> pd.Series:
    text = column.astype(str).str.strip()
    return text.mask(text.str.lower().isin(MISSING), "")


def _require(value: str, column: pd.Series, name: str) -> None:
    present = sorted(set(column) - {""})
    if value not in present:
        close = difflib.get_close_matches(value.lower(), present, n=3, cutoff=0.4)
        hint = f" Did you mean {', '.join(close)}?" if close else f" It holds: {', '.join(present[:10])}."
        raise SchemaError(f"'{value}' is not in column '{name}'.{hint}")


@dataclass(frozen=True)
class Column:
    """Two named values of one column. `merge` maps spellings onto one another."""

    name: str
    a: str
    b: str
    merge: dict[str, str] = field(default_factory=dict)

    @property
    def columns(self) -> list[str]:
        return [self.name]

    def labels(self) -> tuple[str, str]:
        return self.a, self.b

    def assign(self, frame: pd.DataFrame) -> pd.Series:
        values = _clean(frame[self.name]).replace(self.merge)
        spellings: dict[str, set[str]] = {}
        for value in set(values) - {""}:
            spellings.setdefault(value.casefold(), set()).add(value)
        mixed = [sorted(v) for v in spellings.values() if len(v) > 1]
        if mixed:
            raise SchemaError(f"Column '{self.name}' spells one value several ways: {mixed}. Say how to merge them.")
        _require(self.a, values, self.name)
        _require(self.b, values, self.name)
        return values.map({self.a: "a", self.b: "b"})

    def set_to(self, frame: pd.DataFrame, rows: pd.Series, side: str, replace_with) -> pd.DataFrame:
        out = frame.copy()
        out.loc[rows, self.name] = self.a if side == "a" else self.b
        return out


@dataclass(frozen=True)
class Threshold:
    """Group a is `name >= cutoff`, group b is below it."""

    name: str
    cutoff: float

    @property
    def columns(self) -> list[str]:
        return [self.name]

    def labels(self) -> tuple[str, str]:
        return f"{self.name} {self.cutoff:g} or more", f"{self.name} under {self.cutoff:g}"

    def assign(self, frame: pd.DataFrame) -> pd.Series:
        number = pd.to_numeric(_clean(frame[self.name]), errors="coerce")
        side = pd.Series(np.where(number >= self.cutoff, "a", "b"), index=frame.index, dtype=object)
        return side.where(number.notna())

    def set_to(self, frame: pd.DataFrame, rows: pd.Series, side: str, replace_with) -> pd.DataFrame:
        if replace_with is None:
            raise SchemaError("For a numeric rule, pass replace_with=(value for the upper group, value for the lower).")
        out = frame.copy()
        out.loc[rows, self.name] = replace_with[0 if side == "a" else 1]
        return out


@dataclass(frozen=True)
class OneHot:
    """A category spread over two 0/1 columns."""

    name: str
    a: str
    b: str

    @property
    def columns(self) -> list[str]:
        return [self.a, self.b]

    def labels(self) -> tuple[str, str]:
        return self.a, self.b

    def assign(self, frame: pd.DataFrame) -> pd.Series:
        a, b = (pd.to_numeric(_clean(frame[c]), errors="coerce") for c in self.columns)
        side = pd.Series(np.nan, index=frame.index, dtype=object)
        side[(a == 1) & (b == 0)] = "a"
        side[(a == 0) & (b == 1)] = "b"
        return side

    def set_to(self, frame: pd.DataFrame, rows: pd.Series, side: str, replace_with) -> pd.DataFrame:
        out = frame.copy()
        out.loc[rows, self.a] = "1" if side == "a" else "0"
        out.loc[rows, self.b] = "0" if side == "a" else "1"
        return out


Group = Column | Threshold | OneHot


@dataclass(frozen=True)
class Setup:
    outcome: str
    positive: str
    group: Group
    negative: str | None = None


@dataclass(frozen=True)
class Data:
    frame: pd.DataFrame
    setup: Setup
    outcome: pd.Series  # 1.0, 0.0 or NaN
    group: pd.Series  # "a", "b" or NaN
    fingerprint: str

    @property
    def missing_outcomes(self) -> int:
        return int(self.outcome.isna().sum())

    @property
    def missing_groups(self) -> int:
        return int(self.group.isna().sum())


def prepare(frame: pd.DataFrame, setup: Setup) -> Data:
    for name in [setup.outcome, *setup.group.columns]:
        if name not in frame.columns:
            raise SchemaError(f"There is no column '{name}'.")
    frame = frame.reset_index(drop=True)
    values = _clean(frame[setup.outcome])
    _require(setup.positive, values, setup.outcome)
    others = sorted(set(values) - {"", setup.positive})
    negative = setup.negative
    if negative is None:
        if len(others) != 1:
            raise SchemaError(f"Name the negative outcome. Besides '{setup.positive}' the column holds: {others}.")
        negative = others[0]
    else:
        _require(negative, values, setup.outcome)
    outcome = values.map({setup.positive: 1.0, negative: 0.0})
    group = setup.group.assign(frame)
    for side, label in zip("ab", setup.group.labels()):
        if not (group == side).any():
            raise SchemaError(f"Nobody is in the group '{label}'.")
    return Data(frame, setup, outcome, group, fingerprint(frame))
