"""Change the protected field only, rescore, and count changed answers in both directions."""
from __future__ import annotations

from dataclasses import dataclass

from fairvision.engine.rates import Model, score
from fairvision.engine.schema import Data
from fairvision.engine.stats import Z95, wilson


@dataclass(frozen=True)
class FlipResult:
    total_a: int
    total_b: int
    a_gained: int
    a_lost: int
    b_gained: int
    b_lost: int
    unscored: int

    @property
    def changed(self) -> int:
        return self.a_gained + self.a_lost + self.b_gained + self.b_lost

    @property
    def scored(self) -> int:
        return self.total_a + self.total_b - self.unscored

    @property
    def share(self) -> float:
        return self.changed / self.scored if self.scored else float("nan")

    def interval_at(self, z: float) -> tuple[float, float]:
        return wilson(self.changed, self.scored, z)

    @property
    def interval(self) -> tuple[float, float]:
        return self.interval_at(Z95)

    @property
    def worst_interval(self) -> tuple[float, float]:
        """Anyone who could not be flipped or scored may have changed."""
        return self.interval[0], wilson(self.changed + self.unscored, self.scored + self.unscored)[1]

    @property
    def smallest_group(self) -> int:
        return min(self.total_a, self.total_b)


def flip(data: Data, model: Model, replace_with=None) -> FlipResult:
    group = data.setup.group
    is_a, is_b = data.group == "a", data.group == "b"
    swapped = group.set_to(data.frame, is_a, "b", replace_with)
    swapped = group.set_to(swapped, is_b, "a", replace_with)
    moved = group.assign(swapped)
    if not ((moved[is_a] == "b").all() and (moved[is_b] == "a").all()):
        raise ValueError("replace_with does not move people into the other group.")
    before, after = score(model, data.frame), score(model, swapped)
    answered = before.notna() & after.notna() & data.group.notna()
    gained = answered & (before == 0) & (after == 1)
    lost = answered & (before == 1) & (after == 0)
    return FlipResult(
        total_a=int(is_a.sum()), total_b=int(is_b.sum()),
        a_gained=int((gained & is_a).sum()), a_lost=int((lost & is_a).sum()),
        b_gained=int((gained & is_b).sum()), b_lost=int((lost & is_b).sum()),
        unscored=int((~answered).sum()),
    )
