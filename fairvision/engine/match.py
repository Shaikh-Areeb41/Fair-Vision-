"""Compare people who are alike on the features the user calls legitimate."""
from __future__ import annotations

from dataclasses import dataclass
from math import sqrt

import pandas as pd

from fairvision.engine.schema import Data, _clean
from fairvision.engine.stats import Z95

BINS = 5


def binned(column: pd.Series) -> pd.Series:
    """Numbers become up to five equal-sized bands. A missing value is its own band."""
    text = _clean(column)
    number = pd.to_numeric(text, errors="coerce")
    present = text != ""
    if present.any() and number[present].notna().all() and number.nunique() > BINS:
        bands = pd.qcut(number, BINS, labels=False, duplicates="drop")
        return bands.astype("Int64").astype(str).where(present, "")
    return text


@dataclass(frozen=True)
class MatchResult:
    features: tuple[str, ...]
    matched_a: int
    matched_b: int
    unmatched_a: int
    unmatched_b: int
    gap: float
    standard_error: float
    fill_range: tuple[float, float]  # the gap with missing outcomes filled each way
    missing_feature_share: float

    def interval_at(self, z: float) -> tuple[float, float]:
        if not self.matched_a:
            return -1.0, 1.0
        return max(-1.0, self.gap - z * self.standard_error), min(1.0, self.gap + z * self.standard_error)

    @property
    def interval(self) -> tuple[float, float]:
        return self.interval_at(Z95)

    @property
    def worst_interval(self) -> tuple[float, float]:
        low, high = self.interval
        half = Z95 * self.standard_error
        return min(low, self.fill_range[0] - half), max(high, self.fill_range[1] + half)

    @property
    def smallest_group(self) -> int:
        return min(self.matched_a, self.matched_b)

    @property
    def unmatched_share(self) -> float:
        shares = [u / (u + m) if u + m else 0.0 for u, m in
                  ((self.unmatched_a, self.matched_a), (self.unmatched_b, self.matched_b))]
        return max(shares)


def match(data: Data, features: list[str]) -> MatchResult:
    features = [f for f in features if f not in data.setup.group.columns and f != data.setup.outcome]
    table = pd.DataFrame({"side": data.group, "y": data.outcome})
    for name in features:
        table[f"f:{name}"] = binned(data.frame[name])
    table = table[table.side.notna()]
    keys = [f"f:{name}" for name in features]
    strata = table.groupby(keys, sort=False) if keys else [((), table)]

    matched = {"a": 0, "b": 0}
    unmatched = {"a": 0, "b": 0}
    weight_sum = gap_sum = variance = low_sum = high_sum = 0.0
    for _, stratum in strata:
        known = stratum[stratum.y.notna()]
        n = {s: int((known.side == s).sum()) for s in "ab"}
        if not n["a"] or not n["b"]:
            for s in "ab":
                unmatched[s] += n[s]
            continue
        k = {s: float(known.y[known.side == s].sum()) for s in "ab"}
        hole = {s: int(((stratum.side == s) & stratum.y.isna()).sum()) for s in "ab"}
        weight = n["a"] * n["b"] / (n["a"] + n["b"])
        for s in "ab":
            matched[s] += n[s]
        gap_sum += weight * (k["a"] / n["a"] - k["b"] / n["b"])
        # Half an observation is added so that an all-yes stratum is not treated as certain.
        for s in "ab":
            p = (k[s] + 0.5) / (n[s] + 1)
            variance += weight * weight * p * (1 - p) / n[s]
        low_sum += weight * (k["a"] / (n["a"] + hole["a"]) - (k["b"] + hole["b"]) / (n["b"] + hole["b"]))
        high_sum += weight * ((k["a"] + hole["a"]) / (n["a"] + hole["a"]) - k["b"] / (n["b"] + hole["b"]))
        weight_sum += weight

    missing = pd.Series(False, index=data.frame.index)
    for name in features:
        missing |= _clean(data.frame[name]) == ""
    if weight_sum:
        gap, error = gap_sum / weight_sum, sqrt(variance) / weight_sum
        fill = (low_sum / weight_sum, high_sum / weight_sum)
    else:
        gap, error, fill = float("nan"), float("nan"), (-1.0, 1.0)
    return MatchResult(tuple(features), matched["a"], matched["b"], unmatched["a"], unmatched["b"],
                       gap, error, fill, float(missing.mean()))
