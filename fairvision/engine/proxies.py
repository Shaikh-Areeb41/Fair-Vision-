"""Which features stand in for the protected field?"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict

from fairvision.engine.encode import classifier, typed
from fairvision.engine.match import match
from fairvision.engine.rates import Model, observed_rates, predicted_rates
from fairvision.engine.schema import Data

FOLDS = 5


@dataclass(frozen=True)
class Proxy:
    features: tuple[str, ...]
    auc: float | None  # how well the features predict the group, on rows held out
    basis: str  # "neutralised" (model given) or "held equal" (decisions only)
    gap_change: float | None  # reduction in the size of the gap


def _auc(data: Data, features: tuple[str, ...], seed: int) -> float | None:
    known = data.group.notna()
    target = (data.group[known] == "a").astype(int)
    if target.value_counts().min() < FOLDS:
        return None
    table, numeric, text = typed(data.frame.loc[known], list(features))
    folds = StratifiedKFold(FOLDS, shuffle=True, random_state=seed)
    predicted = cross_val_predict(classifier(numeric, text), table, target, cv=folds, method="predict_proba")[:, 1]
    return float(roc_auc_score(target, predicted))


def _typical(column: pd.Series) -> str:
    number = pd.to_numeric(column, errors="coerce")
    if number.notna().any() and number.notna().sum() == (column != "").sum():
        return str(number.median())
    return column[column != ""].mode().iloc[0] if (column != "").any() else ""


def _change(data: Data, features: tuple[str, ...], model: Model | None) -> float | None:
    if model is None:
        before, after = observed_rates(data).gap, match(data, list(features)).gap
    else:
        frame = data.frame.copy()
        for name in features:
            frame[name] = _typical(frame[name])
        neutral = Data(frame, data.setup, data.outcome, data.group, data.fingerprint)
        before, after = predicted_rates(data, model).gap, predicted_rates(neutral, model).gap
    change = abs(before) - abs(after)
    return None if np.isnan(change) else float(change)


def proxies(data: Data, features: list[str], model: Model | None = None, seed: int = 0,
            pairs_of: int = 4) -> list[Proxy]:
    features = [f for f in features if f not in data.setup.group.columns and f != data.setup.outcome]
    basis = "held equal" if model is None else "neutralised"

    def one(group: tuple[str, ...]) -> Proxy:
        return Proxy(group, _auc(data, group, seed), basis, _change(data, group, model))

    singles = sorted((one((f,)) for f in features), key=lambda p: -(p.auc or 0))
    best = [p.features[0] for p in singles[:pairs_of]]
    pairs = sorted((one(pair) for pair in combinations(best, 2)), key=lambda p: -(p.auc or 0))
    return singles + pairs
