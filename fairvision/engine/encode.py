"""Turn text columns into numbers for scikit-learn. Fitted on training rows only."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from fairvision.engine.schema import _clean


def typed(frame: pd.DataFrame, features: list[str]) -> tuple[pd.DataFrame, list[str], list[str]]:
    out, numeric, text = {}, [], []
    for name in features:
        values = _clean(frame[name])
        number = pd.to_numeric(values, errors="coerce")
        present = values != ""
        if present.any() and number[present].notna().all():
            out[name], _ = number, numeric.append(name)
        else:
            out[name], _ = values.astype(object), text.append(name)
    return pd.DataFrame(out, index=frame.index), numeric, text


def encoder(numeric: list[str], text: list[str]) -> ColumnTransformer:
    number = make_pipeline(
        SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True), StandardScaler())
    return ColumnTransformer([
        ("number", number, numeric),
        ("text", OneHotEncoder(handle_unknown="ignore", max_categories=50), text),
    ])


def classifier(numeric: list[str], text: list[str]) -> Pipeline:
    return Pipeline([("encode", encoder(numeric, text)), ("model", LogisticRegression(max_iter=1000))])


def probabilities(model: Pipeline, table: pd.DataFrame) -> np.ndarray:
    return model.predict_proba(table)[:, 1]
