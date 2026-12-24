"""Approval rate per group. Observed and predicted rates are separate types on purpose."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
import pandas as pd

from fairvision.engine.schema import Data
from fairvision.engine.stats import Z95, newcombe, wilson

Model = Callable[[pd.DataFrame], np.ndarray]


def score(model: Model, frame: pd.DataFrame) -> pd.Series:
    """The model's answers as 1.0 or 0.0, NaN where it could not answer."""
    out = np.asarray(model(frame.copy()), dtype=float)
    if out.shape != (len(frame),):
        raise ValueError("The model must return one answer per row.")
    if not np.isin(out[~np.isnan(out)], (0.0, 1.0)).all():
        raise ValueError("The model must answer yes (1) or no (0).")
    return pd.Series(out, index=frame.index)


@dataclass(frozen=True)
class _Rates:
    n_a: int
    k_a: int
    n_b: int
    k_b: int
    missing_a: int
    missing_b: int
    # People whose group is unknown: approved, declined, unknown.
    stray: tuple[int, int, int]

    @property
    def gap(self) -> float:
        return self.k_a / self.n_a - self.k_b / self.n_b if self.n_a and self.n_b else float("nan")

    @property
    def interval(self) -> tuple[float, float]:
        return self.interval_at(Z95)

    def interval_at(self, z: float) -> tuple[float, float]:
        return newcombe(self.k_a, self.n_a, self.k_b, self.n_b, z)

    @property
    def smallest_group(self) -> int:
        return min(self.n_a, self.n_b)

    @property
    def worst_interval(self) -> tuple[float, float]:
        """Covers every way of filling in the missing outcomes and groups."""
        yes, no, unknown = self.stray
        # Each unknown outcome goes against the other side; unknown groups join whichever side widens the range.
        high = newcombe(
            self.k_a + self.missing_a + yes + unknown, self.n_a + self.missing_a + yes + unknown,
            self.k_b, self.n_b + self.missing_b + no,
        )[1]
        low = newcombe(
            self.k_a, self.n_a + self.missing_a + no,
            self.k_b + self.missing_b + yes + unknown, self.n_b + self.missing_b + yes + unknown,
        )[0]
        return min(low, self.interval[0]), max(high, self.interval[1])


class ObservedRates(_Rates):
    label = "approval rate in past decisions"

    @property
    def observed_rate_a(self) -> float:
        return self.k_a / self.n_a

    @property
    def observed_rate_b(self) -> float:
        return self.k_b / self.n_b

    @property
    def wilson_a(self) -> tuple[float, float]:
        return wilson(self.k_a, self.n_a)

    @property
    def wilson_b(self) -> tuple[float, float]:
        return wilson(self.k_b, self.n_b)


class PredictedRates(_Rates):
    label = "approval rate given by the model"

    @property
    def predicted_rate_a(self) -> float:
        return self.k_a / self.n_a

    @property
    def predicted_rate_b(self) -> float:
        return self.k_b / self.n_b

    @property
    def wilson_a(self) -> tuple[float, float]:
        return wilson(self.k_a, self.n_a)

    @property
    def wilson_b(self) -> tuple[float, float]:
        return wilson(self.k_b, self.n_b)


def _count(kind, data: Data, answer: pd.Series):
    def cell(rows: pd.Series) -> tuple[int, int, int]:
        yes = int((rows & (answer == 1)).sum())
        no = int((rows & (answer == 0)).sum())
        return yes, no, int((rows & answer.isna()).sum())

    a, b, stray = cell(data.group == "a"), cell(data.group == "b"), cell(data.group.isna())
    return kind(a[0] + a[1], a[0], b[0] + b[1], b[0], a[2], b[2], stray)


def observed_rates(data: Data) -> ObservedRates:
    return _count(ObservedRates, data, data.outcome)


def predicted_rates(data: Data, model: Model) -> PredictedRates:
    return _count(PredictedRates, data, score(model, data.frame))
