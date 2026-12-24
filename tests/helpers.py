import pandas as pd

from fairvision.engine.schema import Column, Setup

GENDER = Column("gender", "female", "male")
SETUP = Setup(outcome="outcome", positive="Approved", group=GENDER)


def table(women=(30, 100), men=(60, 100), yes="Approved", no="Rejected", extra=None):
    """A table with `approved of total` people per gender."""
    rows = []
    for gender, (approved, total) in (("female", women), ("male", men)):
        for i in range(total):
            row = {"gender": gender, "outcome": yes if i < approved else no}
            # Income is spread the same way in every gender and outcome.
            row["income"] = str(20 + i % 5)
            rows.append(row)
    frame = pd.DataFrame(rows)
    if extra:
        for name, make in extra.items():
            frame[name] = [make(i, r) for i, r in enumerate(rows)]
    return frame
