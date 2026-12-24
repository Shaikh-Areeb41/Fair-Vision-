import pandas as pd
import pytest

from benchmarks.generate import make, suite
from fairvision.engine.check import check
from fairvision.engine.flip import flip
from fairvision.engine.verdict import Verdict

FEATURES = ["income", "history"]


def test_suite_has_twenty_planted_and_ten_clean():
    specs = suite()
    assert len(specs) == 30 and len({s.seed for s in specs}) == 30
    kinds = [s.kind for s in specs]
    assert kinds.count("clean") == 10
    assert all(kinds.count(k) == 5 for k in ("direct", "proxy", "combined", "small"))


def test_same_seed_same_data():
    pd.testing.assert_frame_equal(make("proxy", 3).frame, make("proxy", 3).frame)


def test_planted_direct_bias_is_there():
    case = make("direct", 1)
    assert flip(case.data(), case.model).changed > 0.05 * len(case.frame)


def test_planted_proxy_bias_hides_from_a_flip_but_not_from_the_rates():
    case = make("proxy", 2)
    assert flip(case.data(), case.model).changed == 0
    assert check(case.data(), FEATURES, model=case.model).finding.verdict is Verdict.UNFAIR


@pytest.mark.parametrize("spec", [s for s in suite() if s.kind == "clean"], ids=lambda s: str(s.seed))
def test_clean_data_is_never_called_unfair(spec):
    case = make(spec.kind, spec.seed)
    assert check(case.data(), FEATURES, model=case.model).finding.verdict is not Verdict.UNFAIR
