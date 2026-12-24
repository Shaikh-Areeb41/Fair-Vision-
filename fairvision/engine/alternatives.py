"""Candidate models, built on one set of rows and compared on another. No per-group cutoffs."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import numpy as np
import pandas as pd
from fairlearn.reductions import DemographicParity, ExponentiatedGradient
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

from fairvision.engine.encode import classifier, encoder, typed
from fairvision.engine.proxies import proxies
from fairvision.engine.rates import predicted_rates
from fairvision.engine.schema import Data

PROXY_AUC = 0.7  # product default for "this feature stands in for the group"
MIN_ROWS = 100


@dataclass(frozen=True)
class Candidate:
    name: str
    features: list[str]
    predict: Callable[[pd.DataFrame], np.ndarray]
    rows_scored: int
    agreement_with_past_decisions: float
    gap: float
    interval: tuple[float, float]
    note: str = ""


@dataclass(frozen=True)
class Alternatives:
    candidates: list[Candidate] = field(default_factory=list)
    train_rows: list[int] = field(default_factory=list)
    test_rows: list[int] = field(default_factory=list)
    note: str = ""


def _is_copy_of_group(data: Data, name: str) -> bool:
    group = data.setup.group
    if name in group.columns or name == data.setup.outcome:
        return True
    return any(name.startswith(f"{column}_") for column in group.columns)


def alternatives(data: Data, features: list[str], seed: int = 0) -> Alternatives:
    features = [f for f in features if not _is_copy_of_group(data, f)]
    usable = data.outcome.notna() & data.group.notna()
    rows = data.frame.index[usable]
    if not features or len(rows) < MIN_ROWS:
        return Alternatives(note=(
            f"No alternative was built: it needs allowed features and at least {MIN_ROWS} complete decisions. "
            "Change the model by removing the protected field and any feature that stands in for it."))
    strata = data.group[rows] + data.outcome[rows].astype(int).astype(str)
    if strata.value_counts().min() < 2:
        return Alternatives(note="No alternative was built: a group lacks examples of one of the two outcomes.")
    train, test = train_test_split(rows.to_numpy(), test_size=0.3, random_state=seed, stratify=strata)

    def on(index) -> Data:
        return Data(data.frame.loc[index], data.setup, data.outcome.loc[index], data.group.loc[index],
                    data.fingerprint)

    training, testing = on(train), on(test)
    target = training.outcome.astype(int)

    def judged(name: str, used: list[str], predict, note: str = "") -> Candidate:
        answers = predict(testing.frame)
        rates = predicted_rates(testing, predict)
        agreement = float((answers == testing.outcome.to_numpy()).mean())
        return Candidate(name, used, predict, len(test), agreement, rates.gap, rates.interval, note)

    def plain(used: list[str]):
        table, numeric, text = typed(training.frame, used)
        model = classifier(numeric, text).fit(table, target)
        return lambda frame: model.predict(_like(frame, used, numeric)).astype(float)

    candidates = [judged("All allowed features", features, plain(features))]
    # Which features stand in for the group is decided on the training rows only.
    standing_in = [p.features[0] for p in proxies(training, features, seed=seed, pairs_of=0)
                   if p.auc is not None and p.auc >= PROXY_AUC]
    for name in standing_in:
        used = [f for f in features if f != name]
        if used:
            candidates.append(judged(f"Without {name}", used, plain(used)))
    kept = [f for f in features if f not in standing_in]
    if len(standing_in) > 1 and kept:
        candidates.append(judged("Without any stand-in", kept, plain(kept)))

    table, numeric, text = typed(training.frame, features)
    encode = encoder(numeric, text).fit(table)

    def dense(frame):
        out = encode.transform(frame)
        return out.toarray() if hasattr(out, "toarray") else out

    fair = ExponentiatedGradient(LogisticRegression(max_iter=1000), DemographicParity())
    # The group is used while fitting only. Predicting never sees it.
    fair.fit(dense(table), target, sensitive_features=training.group)
    candidates.append(judged(
        "Retrained under a fairness constraint", features,
        lambda frame: np.asarray(fair.predict(dense(_like(frame, features, numeric)), random_state=seed), float),
        note="This method draws from several models, so similar applicants can get different answers."))
    return Alternatives(candidates, sorted(int(i) for i in train), sorted(int(i) for i in test),
                        "Agreement is with past decisions, which may themselves be unfair.")


def _like(frame: pd.DataFrame, used: list[str], numeric: list[str]) -> pd.DataFrame:
    table, _, _ = typed(frame, used)
    for name in used:
        table[name] = pd.to_numeric(table[name], errors="coerce") if name in numeric else table[name].astype(str)
    return table


@dataclass(frozen=True)
class RepaymentRange:
    low: float
    high: float
    unknown: int
    assumption: str


def repayment_range(approved: np.ndarray, funded_before: np.ndarray, repaid: np.ndarray) -> RepaymentRange:
    """Unpaid share among the newly approved. Repayment is known only for people once funded."""
    approved, funded = np.asarray(approved, bool), np.asarray(funded_before, bool)
    repaid = np.asarray(repaid, float)
    known = approved & funded & ~np.isnan(repaid)
    total = int(approved.sum())
    unknown = total - int(known.sum())
    unpaid = int((repaid[known] == 0).sum())
    low, high = (unpaid / total, (unpaid + unknown) / total) if total else (0.0, 1.0)
    return RepaymentRange(low, high, unknown, (
        f"{unknown} of {total} approved people were never funded or have no record. "
        "The low end assumes all of them repay and the high end that none do."))
