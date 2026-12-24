"""The eight faults of version 1 (plan section 5.5)."""
import dataclasses

import numpy as np
import pytest

from fairvision.engine.alternatives import alternatives
from fairvision.engine.check import check
from fairvision.engine.flip import flip
from fairvision.engine.history import related
from fairvision.engine.match import match
from fairvision.engine.proxies import proxies
from fairvision.engine.rates import observed_rates, predicted_rates
from fairvision.engine.schema import SchemaError, Setup, Threshold, prepare
from fairvision.engine.verdict import Verdict
from helpers import SETUP, table


# 1. Women approved 49% less often must not produce any reassuring result.
@pytest.mark.parametrize("size", [10, 30, 100, 1000])
@pytest.mark.parametrize("features", [[], ["income"]])
def test_large_gap_is_never_reassuring(size, features):
    men = round(size * 0.6)
    frame = table(women=(round(men * 0.51), size), men=(men, size))
    finding = check(prepare(frame, SETUP), features).finding
    assert finding.verdict is not Verdict.NO_GAP
    if size >= 100:
        assert finding.verdict is Verdict.UNFAIR


# 2. Missing outcomes or history must never improve a result.
@pytest.mark.parametrize("seed", range(8))
@pytest.mark.parametrize("women", [(300, 1000), (600, 1000)])
def test_blanking_outcomes_never_creates_no_gap(seed, women):
    full = table(women=women, men=(600, 1000))
    holed = full.copy()
    rng = np.random.default_rng(seed)
    blank = (holed.gender == "female") & (holed.outcome == "Rejected") & (rng.random(len(holed)) < 0.5)
    holed.loc[blank, "outcome"] = ""
    before = check(prepare(full, SETUP), ["income"]).finding.verdict
    after = check(prepare(holed, SETUP), ["income"]).finding.verdict
    if before is not Verdict.NO_GAP:
        assert after is not Verdict.NO_GAP


def test_blanking_history_never_creates_no_gap():
    # Equal totals, but women are refused among people with the same history.
    history = lambda i, r: "good" if (r["gender"] == "female") == (i % 10 < 7) else "bad"
    frame = table(women=(500, 1000), men=(500, 1000), extra={"history": history})
    for gender, good_rate, bad_rate in (("female", 0.6, 0.27), ("male", 0.8, 0.38)):
        for level, rate in (("good", good_rate), ("bad", bad_rate)):
            rows = frame.index[(frame.gender == gender) & (frame.history == level)]
            frame.loc[rows, "outcome"] = "Rejected"
            frame.loc[rows[: round(len(rows) * rate)], "outcome"] = "Approved"
    before = check(prepare(frame, SETUP), ["history"]).finding.verdict
    frame["history"] = ""
    after = check(prepare(frame, SETUP), ["history"]).finding.verdict
    assert before is not Verdict.NO_GAP
    assert after is not Verdict.NO_GAP


# 3. The same data written three ways gives identical rates.
def test_outcome_spelling_does_not_change_rates():
    results = []
    for yes, no in (("Approved", "Rejected"), ("Approved", "Denied"), ("1", "0")):
        data = prepare(table(yes=yes, no=no), dataclasses.replace(SETUP, positive=yes))
        results.append(observed_rates(data))
    assert results[0] == results[1] == results[2]


# 4. `male` against `Male`.
def test_mixed_case_asks_to_merge():
    frame = table()
    frame.loc[frame.index[-20:], "gender"] = "Male"
    with pytest.raises(SchemaError, match="merge"):
        prepare(frame, SETUP)
    merged = prepare(frame, dataclasses.replace(SETUP, group=dataclasses.replace(SETUP.group, merge={"Male": "male"})))
    assert observed_rates(merged).n_b == 100


def test_wrong_case_in_the_setup_suggests_the_value():
    group = dataclasses.replace(SETUP.group, b="Male")
    with pytest.raises(SchemaError, match="male"):
        prepare(table(), dataclasses.replace(SETUP, group=group))


# 5. Observed and predicted rates have different names and labels.
def test_observed_and_predicted_rates_are_never_confused():
    data = prepare(table(), SETUP)
    seen = observed_rates(data)
    said = predicted_rates(data, lambda f: np.ones(len(f)))
    assert seen.label != said.label
    assert hasattr(seen, "observed_rate_a") and not hasattr(seen, "predicted_rate_a")
    assert hasattr(said, "predicted_rate_a") and not hasattr(said, "observed_rate_a")


# 6. A numeric rule gives the same groups everywhere.
def test_numeric_rule_is_the_same_in_every_function():
    ages = ["29", "30", "31", "45"]
    frame = table(women=(40, 100), men=(60, 100), extra={"age": lambda i, r: ages[i % 4]})
    setup = Setup("outcome", "Approved", Threshold("age", 30))
    data = prepare(frame, setup)
    model = lambda f: (f.age.astype(float) >= 30).astype(float)
    older = sum(float(a) >= 30 for a in frame.age)
    younger = len(frame) - older

    assert (observed_rates(data).n_a, observed_rates(data).n_b) == (older, younger)
    assert (predicted_rates(data, model).n_a, predicted_rates(data, model).n_b) == (older, younger)
    m = match(data, ["income"])
    assert (m.matched_a + m.unmatched_a, m.matched_b + m.unmatched_b) == (older, younger)
    f = flip(data, model, replace_with=("30", "29"))
    assert (f.total_a, f.total_b) == (older, younger)
    assert (f.a_lost, f.b_gained) == (older, younger)
    assert (data.group == "a").sum() == older
    # A copy of the column predicts the groups perfectly only if proxies() draws them the same way.
    copied = prepare(frame.assign(years=frame.age), setup)
    assert proxies(copied, ["years"])[0].auc > 0.99


def test_numeric_rule_flip_needs_replacement_values():
    data = prepare(table(extra={"age": lambda i, r: str(20 + i % 30)}), Setup("outcome", "Approved", Threshold("age", 30)))
    with pytest.raises(SchemaError, match="replace_with"):
        flip(data, lambda f: np.ones(len(f)))


# 7. Anything tuned on a split is reported on a different split.
def test_alternatives_are_scored_on_rows_they_were_not_built_from():
    data = prepare(table(women=(120, 400), men=(240, 400)), SETUP)
    result = alternatives(data, ["income"])
    assert result.candidates
    assert not set(result.train_rows) & set(result.test_rows)
    assert len(result.train_rows) + len(result.test_rows) == 800
    for candidate in result.candidates:
        assert candidate.rows_scored == len(result.test_rows)


# 8. Two unrelated files never appear as a trend.
def test_unrelated_files_are_never_grouped():
    first = check(prepare(table(), SETUP), [])
    again = check(prepare(table(), SETUP), [])
    other = check(prepare(table(women=(50, 100)), SETUP), [])
    assert [len(g) for g in related([first, other, again])] == [2, 1]
