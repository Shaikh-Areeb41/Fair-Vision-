"""The tools. Each returns a sentence for the user and figures for the record.

Figures are wrapped in People, Rate or Num so that one function can both hide small groups
and remember which numbers were actually returned.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from fairvision.agent.number_check import Allowed
from fairvision.engine import alternatives as alternatives_
from fairvision.engine import proxies as proxies_
from fairvision.engine.encode import typed
from fairvision.engine.flip import flip
from fairvision.engine.match import match
from fairvision.engine.rates import Model, observed_rates, predicted_rates, score
from fairvision.engine.schema import Data, Threshold

SMALL = 10


@dataclass(frozen=True)
class People:
    n: int


@dataclass(frozen=True)
class Rate:
    value: float


@dataclass(frozen=True)
class Num:
    value: float


@dataclass(frozen=True)
class OnScreen:
    """Shown to the user on this machine, never sent to a language model."""

    value: object


def small(*counts: int) -> bool:
    return any(0 < n < SMALL for n in counts)


def quote(text: str) -> str:
    """Text from the user's file, shortened and without control characters."""
    return "".join(c for c in str(text) if c.isprintable())[:80]


def render(value, allowed: Allowed, safe: bool):
    if isinstance(value, People):
        if safe and small(value.n):
            return "under 10"
        allowed.add_count(value.n)
        return value.n
    if isinstance(value, (Rate, Num)):
        number = float(value.value)
        if number != number:
            return None
        if isinstance(value, Rate):
            allowed.add_rate(number)
        else:
            allowed.add_decimal(number)
            if number == int(number):
                allowed.add_count(int(number))
        return round(number, 4)
    if isinstance(value, OnScreen):
        return render(value.value, allowed, safe)
    if isinstance(value, dict):
        return {k: render(v, allowed, safe) for k, v in value.items() if not (safe and isinstance(v, OnScreen))}
    if isinstance(value, list):
        return [render(v, allowed, safe) for v in value]
    return value


class ToolError(ValueError):
    pass


def pct(x: float) -> str:
    return f"{x * 100:.1f}%"


class Toolbox:
    def __init__(self, data: Data, legitimate: list[str], other: list[str], model: Model | None,
                 replace_with=None, margin: float = 0.05, seed: int = 0) -> None:
        self.data, self.model, self.replace_with, self.margin, self.seed = data, model, replace_with, margin, seed
        group = data.setup.group
        own = [*group.columns, data.setup.outcome]
        self.legitimate = [f for f in legitimate if f not in own]
        self.features = self.legitimate + [f for f in other if f not in own and f not in self.legitimate]
        self.labels = [quote(label) for label in group.labels()]
        self.column = quote(group.name)
        # With a model, matching and stand-ins are about the model's answers, not past decisions.
        self.judged = data if model is None else Data(
            data.frame, data.setup, score(model, data.frame), data.group, data.fingerprint)

    @property
    def names(self) -> list[str]:
        return [self.column, *map(quote, self.features)]

    def extra_numbers(self, allowed: Allowed) -> None:
        allowed.add_rate(self.margin, 0.95)
        if isinstance(self.data.setup.group, Threshold):
            allowed.add_decimal(self.data.setup.group.cutoff)
            allowed.add_count(int(self.data.setup.group.cutoff))

    def _rates(self):
        return observed_rates(self.data) if self.model is None else predicted_rates(self.data, self.model)

    def describe_data(self):
        d = self.data
        columns = []
        for name in self.features:
            _, numeric, _ = typed(d.frame, [name])
            missing = int((d.frame[name].astype(str).str.strip() == "").sum())
            columns.append({"name": quote(name), "kind": "number" if numeric else "text", "missing": People(missing),
                            "use": "legitimate" if name in self.legitimate else "other"})
        a, b = int((d.group == "a").sum()), int((d.group == "b").sum())
        facts = {"rows": People(len(d.frame)), "protected_column": self.column,
                 "groups": [{"name": self.labels[0], "people": People(a)}, {"name": self.labels[1], "people": People(b)}],
                 "columns": columns, "missing_outcomes": People(d.missing_outcomes)}
        summary = (f"{len(d.frame)} rows. '{self.labels[0]}' has {a} people and "
                   f"'{self.labels[1]}' has {b}.")
        return summary, facts

    def compare_rates(self):
        r = self._rates()
        groups, hidden = [], False
        for label, k, n in ((self.labels[0], r.k_a, r.n_a), (self.labels[1], r.k_b, r.n_b)):
            entry = {"name": label, "people": People(n), "approved": People(k)}
            if small(n, k, n - k) or not n:
                hidden = True
                if not small(k):
                    entry["approved"] = "withheld"
            if n:
                entry["rate"] = OnScreen(Rate(k / n)) if small(n, k, n - k) else Rate(k / n)
            groups.append(entry)
        facts = {"measure": r.label, "groups": groups}
        if not hidden:
            facts["gap"], facts["interval_95"] = Rate(r.gap), [Rate(r.interval[0]), Rate(r.interval[1])]
        parts = [f"'{label}' {k} of {n}" + (f" ({pct(k / n)})" if n else "")
                 for label, k, n in ((self.labels[0], r.k_a, r.n_a), (self.labels[1], r.k_b, r.n_b))]
        return f"Approved: {parts[0]}, {parts[1]}.", facts

    def flip_field(self):
        if self.model is None:
            raise ToolError("There is no model to flip. Only past decisions were given.")
        f = flip(self.data, self.model, self.replace_with)
        ways = (f.a_gained, f.a_lost, f.b_gained, f.b_lost)
        facts = {"changed": People(f.changed), "scored": People(f.scored), "unscored": People(f.unscored)}
        if not small(f.changed, *ways):
            facts["share"] = Rate(f.share)
            facts["by_group"] = [
                {"name": self.labels[0], "gained": People(f.a_gained), "lost": People(f.a_lost)},
                {"name": self.labels[1], "gained": People(f.b_gained), "lost": People(f.b_lost)}]
        return f"{f.changed} of {f.scored} answers change when only {self.column} changes.", facts

    def match_people(self):
        if not self.legitimate:
            raise ToolError("No legitimate features were chosen, so people cannot be matched.")
        m = match(self.judged, self.legitimate)
        facts = {"matched_on": [quote(f) for f in self.legitimate],
                 "matched": [People(m.matched_a), People(m.matched_b)],
                 "unmatched": [People(m.unmatched_a), People(m.unmatched_b)],
                 "matched_total": OnScreen(People(m.matched_a + m.matched_b)),
                 "unmatched_total": OnScreen(People(m.unmatched_a + m.unmatched_b))}
        summary = (f"{m.matched_a + m.matched_b} people had a match; "
                   f"{m.unmatched_a + m.unmatched_b} did not.")
        if m.matched_a and m.matched_b and not small(m.matched_a, m.matched_b):
            facts["gap"], facts["interval_95"] = Rate(m.gap), [Rate(m.interval[0]), Rate(m.interval[1])]
            summary += f" Among matched people the gap is {abs(m.gap) * 100:.1f} points."
        return summary, facts

    def _enough_people(self) -> None:
        if small(int((self.data.group == "a").sum()), int((self.data.group == "b").sum())):
            raise ToolError("A group is too small for this test.")

    def find_proxies(self):
        self._enough_people()
        if not self.features:
            raise ToolError("There are no other columns to test.")
        found = proxies_.proxies(self.judged, self.features, model=self.model, seed=self.seed)[:5]
        facts = {"stand_ins": [{
            "columns": [quote(f) for f in p.features], "predicts_group_auc": Num(float("nan") if p.auc is None else p.auc),
            "gap_reduction": Rate(float("nan") if p.gap_change is None else p.gap_change), "basis": p.basis}
            for p in found]}
        top = found[0]
        summary = f"{', '.join(map(quote, top.features))} best predicts {self.column}"
        summary += "." if top.auc is None else f" (score {top.auc:.2f}, where 0.50 is chance)."
        if top.auc is not None:
            facts["chance"] = Num(0.5)
        return summary, facts

    def neutralise_feature(self, feature: str):
        self._enough_people()
        names = {quote(f): f for f in self.features}
        if feature not in names:
            raise ToolError("That is not one of the columns.")
        change = proxies_._change(self.judged, (names[feature],), self.model)
        basis = "held equal" if self.model is None else "neutralised"
        facts = {"column": feature, "basis": basis,
                 "gap_reduction": Rate(float("nan") if change is None else change)}
        if change is None:
            return f"The effect of {feature} could not be measured.", facts
        word = "narrows" if change >= 0 else "widens"
        return f"With {feature} {basis}, the gap {word} by {abs(change) * 100:.1f} points.", facts

    def try_alternatives(self):
        self._enough_people()
        result = alternatives_.alternatives(self.data, self.features, seed=self.seed)
        facts = {"note": result.note if result.candidates else "No alternative was built.",
                 "compared": Num(len(result.candidates)), "candidates": [{
            "name": quote(c.name), "agreement_with_past_decisions": Rate(c.agreement_with_past_decisions),
            "gap": Rate(c.gap), "rows_scored": People(c.rows_scored)} for c in result.candidates]}
        if not result.candidates:
            return "No alternative model was built.", facts
        best = min(result.candidates, key=lambda c: abs(c.gap))
        return (f"{len(result.candidates)} alternative models compared. The smallest gap is "
                f"{abs(best.gap) * 100:.1f} points ({quote(best.name)})."), facts
