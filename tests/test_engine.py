import numpy as np
import pandas as pd
import pytest

from fairvision.engine.alternatives import alternatives, repayment_range
from fairvision.engine.check import check
from fairvision.engine.flip import flip
from fairvision.engine.load import LoadError, load_csv, propose
from fairvision.engine.match import match
from fairvision.engine.proxies import proxies
from fairvision.engine.rates import observed_rates, wilson
from fairvision.engine.schema import Column, OneHot, SchemaError, Setup, prepare
from fairvision.engine.verdict import Verdict
from helpers import SETUP, table

sim = {"sim": lambda i, r: "no" if r["gender"] == "female" and i % 3 else "yes"}


def test_load_reads_text_as_written_and_counts_bad_rows(tmp_path):
    path = tmp_path / "a.csv"
    path.write_text("gender,outcome\nfemale,1\nmale,0,extra\nmale,1\n", encoding="utf-8")
    loaded = load_csv(path)
    assert (len(loaded.frame), loaded.dropped_rows) == (2, 1)
    assert list(loaded.frame.outcome) == ["1", "1"]


@pytest.mark.parametrize("text", ["", "gender,outcome\n"])
def test_empty_file_is_an_error(tmp_path, text):
    path = tmp_path / "a.csv"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(LoadError, match="no rows"):
        load_csv(path)


@pytest.mark.parametrize("name", ["model.pkl", "model.joblib"])
def test_pickles_are_refused_unopened(tmp_path, name):
    with pytest.raises(LoadError, match="CSV"):
        load_csv(tmp_path / name)


def test_proposal_lists_candidates_and_decides_nothing():
    proposal = propose(table())
    assert "outcome" in proposal.outcome_candidates
    assert "gender" in proposal.protected_candidates


def test_urdu_columns_and_values(tmp_path):
    rows = ["صنف,فیصلہ"] + ["عورت,منظور"] * 30 + ["عورت,مسترد"] * 70 + ["مرد,منظور"] * 60 + ["مرد,مسترد"] * 40
    path = tmp_path / "urdu.csv"
    path.write_text("\n".join(rows), encoding="utf-8")
    frame = load_csv(path).frame
    assert "صنف" in propose(frame).protected_candidates
    data = prepare(frame, Setup("فیصلہ", "منظور", Column("صنف", "عورت", "مرد")))
    assert observed_rates(data).gap == pytest.approx(-0.3)
    assert check(data, []).finding.verdict is Verdict.UNFAIR


def test_missing_group_value_is_an_error_not_a_zero():
    with pytest.raises(SchemaError, match="not in"):
        prepare(table(), Setup("outcome", "Approved", Column("gender", "woman", "male")))


def test_single_group_is_an_error():
    with pytest.raises(SchemaError):
        prepare(table(women=(0, 0)), SETUP)


def test_third_outcome_value_needs_the_negative_named():
    frame = table()
    frame.loc[0, "outcome"] = "Pending"
    with pytest.raises(SchemaError, match="negative"):
        prepare(frame, SETUP)
    data = prepare(frame, Setup("outcome", "Approved", SETUP.group, negative="Rejected"))
    assert data.missing_outcomes == 1


def test_wilson_interval_matches_published_value():
    low, high = wilson(8, 10)
    assert (low, high) == (pytest.approx(0.4902, abs=1e-4), pytest.approx(0.9433, abs=1e-4))


def test_verdicts():
    def verdict(women, men):
        return check(prepare(table(women, men), SETUP), []).finding.verdict
    assert verdict((300, 1000), (600, 1000)) is Verdict.UNFAIR
    assert verdict((5000, 10000), (5000, 10000)) is Verdict.NO_GAP
    assert verdict((50, 100), (50, 100)) is Verdict.NOT_ENOUGH  # wide interval
    assert verdict((0, 29), (500, 1000)) is Verdict.NOT_ENOUGH  # group under 30


def test_margin_is_adjustable():
    data = prepare(table((5000, 10000), (5000, 10000)), SETUP)
    assert check(data, [], margin=0.001).finding.verdict is Verdict.NOT_ENOUGH


def test_decisions_only_never_says_the_model_reacts():
    finding = check(prepare(table((300, 1000), (600, 1000)), SETUP), ["income"]).finding
    assert finding.mode == "decisions only"
    assert "approved less often" in finding.statement
    assert "chang" not in finding.statement.lower()


def test_flip_changes_only_the_protected_field():
    data = prepare(table(), SETUP)
    seen = []
    def model(f):
        seen.append(f.copy())
        return (f.gender == "male").astype(float)
    result = flip(data, model)
    assert (result.a_gained, result.b_lost, result.changed) == (100, 100, 200)
    pd.testing.assert_frame_equal(seen[0].drop(columns="gender"), seen[1].drop(columns="gender"))
    finding = check(data, [], model=model).finding
    assert finding.verdict is Verdict.UNFAIR
    assert "Changing only gender changes the answer" in finding.statement


def test_rows_the_model_cannot_score_block_no_gap():
    data = prepare(table((5000, 10000), (5000, 10000)), SETUP)
    def model(f):
        out = np.ones(len(f))
        out[::5] = np.nan
        return out
    assert flip(data, model).unscored > 0
    assert check(data, [], model=model).finding.verdict is not Verdict.NO_GAP


def test_one_hot_columns_flip_together_and_are_excluded_from_candidates():
    frame = table((120, 400), (240, 400))
    frame["g_f"] = (frame.gender == "female").map({True: "1", False: "0"})
    frame["g_m"] = (frame.gender == "male").map({True: "1", False: "0"})
    frame = frame.drop(columns="gender")
    data = prepare(frame, Setup("outcome", "Approved", OneHot("gender", "g_f", "g_m")))
    result = flip(data, lambda f: ((f.g_m == "1") & (f.g_f == "0")).astype(float))
    assert result.changed == 800
    for candidate in alternatives(data, ["income", "g_f", "g_m"]).candidates:
        assert candidate.features == ["income"]


def test_protected_fields_are_excluded_from_fairer_candidates():
    frame = table((120, 400), (240, 400))
    frame["gender_female"] = (frame.gender == "female").astype(int).astype(str)
    data = prepare(frame, SETUP)
    for candidate in alternatives(data, ["gender", "gender_female", "income"]).candidates:
        assert candidate.features == ["income"]
        rows = data.frame.copy()
        swapped = rows.assign(gender=rows.gender.map({"female": "male", "male": "female"}))
        assert (candidate.predict(rows) == candidate.predict(swapped)).all()


def test_alternatives_without_training_data_invent_nothing():
    result = alternatives(prepare(table(), SETUP), [])
    assert result.candidates == [] and result.note


def test_missing_values_unequal_between_groups_are_reported_and_block_no_gap():
    frame = table((5000, 10000), (5000, 10000))
    frame.loc[frame.index[:1500], "outcome"] = ""
    data = prepare(frame, SETUP)
    result = observed_rates(data)
    assert (result.missing_a, result.missing_b) == (1500, 0)
    assert check(data, []).finding.verdict is not Verdict.NO_GAP


def test_match_reports_people_without_a_match():
    frame = table(extra={"job": lambda i, r: "x" if r["gender"] == "female" else ("x" if i % 2 else "y")})
    result = match(prepare(frame, SETUP), ["job"])
    assert (result.unmatched_a, result.unmatched_b) == (0, 50)


def test_proxies_rank_the_feature_that_predicts_the_group():
    data = prepare(table((300, 1000), (600, 1000), extra=sim), SETUP)
    found = proxies(data, ["income", "sim"])
    assert found[0].features == ("sim",) or "sim" in found[0].features
    single = {p.features: p for p in found}
    assert single[("sim",)].auc > 0.7 > single[("income",)].auc
    assert ("sim", "income") in single or ("income", "sim") in single
    assert single[("sim",)].basis == "held equal"
    model = lambda f: (f.sim == "yes").astype(float)
    used = {p.features: p for p in proxies(data, ["income", "sim"], model=model)}
    assert used[("sim",)].basis == "neutralised"
    assert used[("sim",)].gap_change > 0.5


def test_repayment_is_a_range_when_outcomes_are_unknown():
    approved = np.array([1, 1, 1, 1], bool)
    funded = np.array([1, 1, 0, 0], bool)
    repaid = np.array([1, 0, np.nan, np.nan])
    result = repayment_range(approved, funded, repaid)
    assert (result.low, result.high, result.unknown) == (0.25, 0.75, 2)
    assert "never funded" in result.assumption


def test_a_fair_model_is_not_blamed_for_past_decisions():
    data = prepare(table((3000, 10000), (6000, 10000)), SETUP)
    result = check(data, ["income"], model=lambda f: (f.income.astype(int) >= 22).astype(float))
    assert result.finding.verdict is Verdict.NO_GAP
    assert result.past.observed_rate_a == pytest.approx(0.3)
    assert check(data, ["income"]).finding.verdict is Verdict.UNFAIR


def test_model_findings_name_the_model():
    data = prepare(table((5000, 10000), (5000, 10000), extra=sim), SETUP)
    finding = check(data, ["income"], model=lambda f: (f.sim == "yes").astype(float)).finding
    assert finding.statement.startswith("The model approves")


def test_infinite_numbers_count_as_missing():
    frame = table((120, 400), (240, 400))
    frame.loc[frame.index[::9], "income"] = "inf"
    assert alternatives(prepare(frame, SETUP), ["income"]).candidates


def test_unknown_feature_is_a_readable_error():
    with pytest.raises(SchemaError, match="no column 'salary'"):
        check(prepare(table(), SETUP), ["salary"])
