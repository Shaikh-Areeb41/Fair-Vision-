"""What goes over the wire. The web app's types are generated from these."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class GroupIn(BaseModel):
    column: str
    a: str = ""
    b: str = ""
    cutoff: float | None = None
    merge: dict[str, str] = {}


class SetupIn(BaseModel):
    outcome: str
    positive: str
    negative: str | None = None
    group: GroupIn
    legitimate: list[str] = []
    other: list[str] = []
    repaid: str | None = None
    repaid_yes: str = "yes"
    margin: float = Field(0.05, gt=0, lt=1)


class ModelIn(BaseModel):
    kind: Literal["none", "sample", "url"] = "none"
    url: str | None = None


class CheckIn(BaseModel):
    file_id: str
    setup: SetupIn
    model: ModelIn = ModelIn()
    consent: bool = False


class Column(BaseModel):
    name: str
    numeric: bool
    values: list[str]


class FileOut(BaseModel):
    file_id: str
    name: str
    rows: int
    dropped_rows: int
    sample: bool
    columns: list[Column]
    outcome_candidates: list[str]
    protected_candidates: list[str]
    suggested: SetupIn | None


class PreviewOut(BaseModel):
    model: str | None
    hosted: bool
    preview: str | None


class Created(BaseModel):
    id: str


class Step(BaseModel):
    tool: str
    hypothesis: str
    reason: str
    facts: dict
    added_by_fairvision: bool


class CandidateOut(BaseModel):
    name: str
    features: list[str]
    agreement: float
    gap: float
    low: float
    high: float
    rows_scored: int
    unpaid_low: float | None = None
    unpaid_high: float | None = None


class Decision(BaseModel):
    view: str
    name: str
    reason: str
    date: str = ""


class DecisionIn(BaseModel):
    view: str
    name: str = Field(min_length=1)
    reason: str = Field(min_length=1)


class CheckOut(BaseModel):
    id: str
    status: Literal["running", "finished", "stopped", "failed"]
    error: str | None = None
    file_name: str
    sample: bool
    rows: int
    setup: SetupIn
    labels: list[str]
    has_model: bool
    mode: str
    verdict: str | None = None
    tests: dict[str, dict] = {}
    test_verdicts: dict[str, str] = {}
    steps: list[Step] = []
    explanation: str = ""
    explanation_source: str = "template"
    agent_unavailable: bool = False
    candidates: list[CandidateOut] = []
    repayment: bool = False
    decision: Decision | None = None


class Recent(BaseModel):
    id: str
    file_name: str
    created: str
    verdict: str | None


class Band(BaseModel):
    a: list[float] | None
    b: list[float] | None


class Strength(BaseModel):
    column: str
    bands: list[Band]


class ViewOut(BaseModel):
    rows: list[int]
    side: list[str | None]
    ok: list[bool | None]
    changed: list[bool]
    held_out: bool = False
    strength: Strength | None = None


class PersonOut(BaseModel):
    row: int
    side: str | None
    values: dict[str, str]
    recorded: bool | None
    answer: bool | None
    flipped: bool | None
