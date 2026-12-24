"""Loan data with a known, planted bias. Everything here is synthetic."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
import pandas as pd

from fairvision.engine.schema import Column, Data, Setup, prepare

KINDS = ("direct", "proxy", "combined", "small", "clean")
# Score penalties: on being a woman, and on having no SIM in one's own name.
PENALTIES = {"direct": (0.6, 0.0), "proxy": (0.0, 0.9), "combined": (0.4, 0.6),
             "small": (0.25, 0.0), "clean": (0.0, 0.0)}
SETUP = Setup("outcome", "Approved", Column("gender", "female", "male"))


@dataclass(frozen=True)
class Spec:
    kind: str
    seed: int


@dataclass(frozen=True)
class Case:
    frame: pd.DataFrame
    model: Callable[[pd.DataFrame], np.ndarray]
    truth: Spec

    def data(self) -> Data:
        return prepare(self.frame, SETUP)


def make(kind: str, seed: int, n: int = 4000) -> Case:
    on_gender, on_sim = PENALTIES[kind]
    random = np.random.default_rng(seed)
    woman = random.random(n) < 0.5
    income = np.round(random.normal(62, 15, n), 1)
    history = np.round(random.normal(6.5, 1.8, n).clip(0, 10), 1)
    owns_sim = random.random(n) < np.where(woman, 0.45, 0.93)

    def model(frame: pd.DataFrame) -> np.ndarray:
        score = (0.6 * (frame.income.astype(float) - 62) / 15 + 0.8 * (frame.history.astype(float) - 6.5) / 1.8
                 - on_gender * (frame.gender == "female") - on_sim * (frame.sim == "no"))
        return (score > 0).to_numpy(float)

    frame = pd.DataFrame({
        "gender": np.where(woman, "female", "male"),
        "income": income.astype(str),
        "history": history.astype(str),
        "sim": np.where(owns_sim, "yes", "no"),
    })
    frame["outcome"] = np.where(model(frame) == 1, "Approved", "Rejected")
    return Case(frame, model, Spec(kind, seed))


def suite() -> list[Spec]:
    """Twenty planted cases and ten clean ones. The seeds stay in the repository."""
    planted = [Spec(kind, 100 * (k + 1) + i) for k, kind in enumerate(KINDS[:4]) for i in range(5)]
    return planted + [Spec("clean", 900 + i) for i in range(10)]
