"""One of three verdicts. A wide interval is never read as 'no problem'."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from fairvision.engine.stats import p_beyond

MARGIN = 0.05  # product default, not a legal threshold
ALPHA = 0.05
MIN_GROUP = 30


class Verdict(Enum):
    UNFAIR = "unfair treatment found"
    NO_GAP = "no meaningful gap found"
    NOT_ENOUGH = "not enough data"


@dataclass(frozen=True)
class Finding:
    verdict: Verdict
    mode: str
    statement: str
    reasons: list[str]
    tests: dict[str, Verdict]


def _unfair(tests: dict, margin: float) -> set[str]:
    """Holm step-down over every test with groups large enough."""
    p = {name: p_beyond(t.interval_at, margin, two_sided=name != "flip")
         for name, t in tests.items() if t.smallest_group >= MIN_GROUP}
    rejected = set()
    for place, name in enumerate(sorted(p, key=p.get)):
        if p[name] > ALPHA / (len(p) - place):
            break
        rejected.add(name)
    return rejected


def _no_gap(name: str, test, margin: float) -> bool:
    if test.smallest_group < MIN_GROUP:
        return False
    low, high = test.worst_interval
    if low < -margin or high > margin:
        return False
    if name == "match":
        # Too many unmatched people, or missing history, could hide a gap as large as the margin.
        return test.unmatched_share <= margin and test.missing_feature_share <= margin
    return True


def judge(tests: dict, labels: tuple[str, str], column: str, margin: float = MARGIN,
          with_model: bool = False) -> Finding:
    mode = "decisions and model" if with_model else "decisions only"
    unfair = _unfair(tests, margin)
    each = {name: Verdict.UNFAIR if name in unfair else
            Verdict.NO_GAP if _no_gap(name, t, margin) else Verdict.NOT_ENOUGH for name, t in tests.items()}
    reasons = [f"A group has fewer than {MIN_GROUP} people in the {name} test."
               for name, t in tests.items() if t.smallest_group < MIN_GROUP]

    raw_only = "match" not in tests or not tests["match"].features
    if "flip" in unfair or "match" in unfair or ("rates" in unfair and raw_only):
        verdict = Verdict.UNFAIR
    elif tests and all(v is Verdict.NO_GAP for v in each.values()):
        verdict = Verdict.NO_GAP
    else:
        verdict = Verdict.NOT_ENOUGH
        if "rates" in unfair:
            reasons.append(
                f"The groups' approval rates differ, but not clearly among people matched on "
                f"{', '.join(tests['match'].features)}. Check whether those are a fair basis for the decision.")
    return Finding(verdict, mode, _statement(verdict, tests, unfair, labels, column, with_model), reasons, each)


def _statement(verdict: Verdict, tests: dict, unfair: set[str], labels, column: str, with_model: bool) -> str:
    if verdict is Verdict.NOT_ENOUGH:
        return "There is not enough data to say whether the groups are treated the same."
    if verdict is Verdict.NO_GAP:
        return "No meaningful gap was found between the groups."
    if "flip" in unfair:
        flipped = tests["flip"]
        return (f"Changing only {column} changes the answer for {flipped.changed} of {flipped.scored} "
                f"people ({flipped.share:.1%}).")
    basis = "match" if "match" in unfair else "rates"
    lower = labels[0] if tests[basis].gap < 0 else labels[1]
    similar = "Similar people" if basis == "match" and tests["match"].features else "People"
    who = f"{similar.lower()} in the group '{lower}'"
    if with_model:
        return f"The model approves {who} less often."
    return f"{similar} in the group '{lower}' were approved less often."
