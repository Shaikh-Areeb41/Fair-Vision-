"""The fixed set of tests that runs without a language model."""
from __future__ import annotations

from dataclasses import dataclass, replace

from fairvision.engine.flip import flip
from fairvision.engine.match import match
from fairvision.engine.rates import Model, ObservedRates, observed_rates, predicted_rates, score
from fairvision.engine.schema import Data, SchemaError
from fairvision.engine.verdict import MARGIN, Finding, judge


@dataclass(frozen=True)
class Check:
    fingerprint: str
    setup: object
    tests: dict
    finding: Finding
    past: ObservedRates  # past decisions, kept apart from anything the model says


def check(data: Data, features: list[str], model: Model | None = None, margin: float = MARGIN,
          replace_with=None) -> Check:
    for name in features:
        if name not in data.frame.columns:
            raise SchemaError(f"There is no column '{name}'.")
    # With a model, every test is about the model's answers, never about past decisions.
    judged = data if model is None else replace(data, outcome=score(model, data.frame))
    tests: dict = {"rates": observed_rates(data) if model is None else predicted_rates(data, model)}
    if features:
        tests["match"] = match(judged, features)
    if model is not None:
        tests["flip"] = flip(data, model, replace_with)
    group = data.setup.group
    finding = judge(tests, group.labels(), group.name, margin, with_model=model is not None)
    return Check(data.fingerprint, data.setup, tests, finding, observed_rates(data))
